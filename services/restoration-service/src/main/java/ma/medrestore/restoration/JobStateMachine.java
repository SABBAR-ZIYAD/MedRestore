package ma.medrestore.restoration;

import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.sql.Timestamp;
import java.time.Clock;
import java.time.Instant;
import java.util.List;
import java.util.Map;
import java.util.UUID;

@Service
public class JobStateMachine {
    public record Current(UUID job,UUID source,UUID attemptId,int number,String jobStatus,String attemptStatus,
                          Instant eligible,Instant started,JobRepository.Model model) {}
    public record Timeout(UUID job,int attemptNumber) {}
    private final JdbcTemplate jdbc;
    private final JobRepository repository;
    private final Clock clock;

    public JobStateMachine(JdbcTemplate jdbc,JobRepository repository,Clock clock) {
        this.jdbc=jdbc;this.repository=repository;this.clock=clock;
    }

    private Current current(UUID job,int number) {
        var locked=jdbc.query("SELECT j.id,j.source_asset_id,j.status,j.attempt_count,m.id,m.model_name,m.version FROM restoration_jobs j JOIN model_versions m ON m.id=j.model_version_id WHERE j.id=? FOR UPDATE OF j",
                (r,n)->new Object[]{r.getObject(1,UUID.class),r.getObject(2,UUID.class),r.getString(3),r.getInt(4),
                        new JobRepository.Model(r.getObject(5,UUID.class),r.getString(6),r.getString(7))},job);
        if(locked.isEmpty())return null;
        Object[] row=locked.get(0);
        if("COMPLETED".equals(row[2])||"FAILED".equals(row[2])||(int)row[3]!=number)return null;
        return jdbc.query("SELECT id,status,eligible_at,started_at FROM processing_attempts WHERE job_id=? AND attempt_number=? AND status IN ('PENDING','PROCESSING')",
                (r,n)->new Current(job,(UUID)row[1],r.getObject(1,UUID.class),number,(String)row[2],r.getString(2),
                        r.getTimestamp(3).toInstant(),r.getTimestamp(4)==null?null:r.getTimestamp(4).toInstant(),
                        (JobRepository.Model)row[4]),job,number).stream().findFirst().orElse(null);
    }

    @Transactional
    public void started(UUID job,int number) {
        Current c=current(job,number);if(c==null)return;
        Instant now=clock.instant();if(now.isBefore(c.eligible())||!"PENDING".equals(c.attemptStatus()))return;
        jdbc.update("UPDATE processing_attempts SET status='PROCESSING',started_at=? WHERE id=?",Timestamp.from(now),c.attemptId());
        jdbc.update("UPDATE restoration_jobs SET status='PROCESSING' WHERE id=?",job);
    }

    @Transactional
    public void succeeded(UUID job,int number,UUID result,long durationMs) {
        if(durationMs<0)return;
        Current c=current(job,number);if(c==null)return;
        Instant now=clock.instant();if(now.isBefore(c.eligible()))return;
        if(c.started()!=null&&!now.isBefore(c.started().plusSeconds(60))) {
            failLocked(c,"PROCESSING_TIMEOUT",true,now);return;
        }
        Instant start=c.started()==null?now:c.started();
        jdbc.update("UPDATE processing_attempts SET status='SUCCEEDED',started_at=?,finished_at=? WHERE id=?",
                Timestamp.from(start),Timestamp.from(now),c.attemptId());
        jdbc.update("UPDATE restoration_jobs SET status='COMPLETED',result_asset_id=?,result_available=true,inference_duration_ms=?,completed_at=? WHERE id=?",
                result,durationMs,Timestamp.from(now),job);
        repository.terminalEvent("restoration.completed",job,Map.of("jobId",job,"sourceAssetId",c.source(),
                "resultAssetId",result,"terminalAt",now.toString()));
    }

    @Transactional
    public void failed(UUID job,int number,String error,boolean reportedRetryable) {
        if(!List.of("ASSET_TIMEOUT","STORAGE_UNAVAILABLE","PROCESSING_TIMEOUT","INVALID_IMAGE","UNSUPPORTED_MODEL",
                "CHECKPOINT_NOT_FOUND","SOURCE_DELETED","INVALID_MODEL_OUTPUT").contains(error))return;
        Current c=current(job,number);if(c==null)return;
        Instant now=clock.instant();if(now.isBefore(c.eligible()))return;
        boolean deadlineReached=c.started()!=null&&!now.isBefore(c.started().plusSeconds(60));
        if(deadlineReached)error="PROCESSING_TIMEOUT";
        boolean retryable=List.of("ASSET_TIMEOUT","STORAGE_UNAVAILABLE","PROCESSING_TIMEOUT").contains(error);
        if(!deadlineReached && retryable!=reportedRetryable)return;
        failLocked(c,error,retryable,now);
    }

    private void failLocked(Current c,String error,boolean retryable,Instant now) {
        Instant start=c.started()==null?now:c.started();
        jdbc.update("UPDATE processing_attempts SET status='FAILED',started_at=?,finished_at=?,error_code=?,retryable=? WHERE id=?",
                Timestamp.from(start),Timestamp.from(now),error,retryable,c.attemptId());
        if(retryable&&c.number()<3) {
            int next=c.number()+1;Instant eligible=now.plusSeconds(c.number()==1?5:15);
            jdbc.update("UPDATE restoration_jobs SET status='PENDING',attempt_count=? WHERE id=?",next,c.job());
            jdbc.update("INSERT INTO processing_attempts(id,job_id,attempt_number,status,eligible_at) VALUES(?,?,?,'PENDING',?)",
                    UUID.randomUUID(),c.job(),next,Timestamp.from(eligible));
            repository.retryCommand(c.job(),c.source(),c.model(),next,eligible);
        } else {
            jdbc.update("UPDATE restoration_jobs SET status='FAILED',failure_reason=?,completed_at=? WHERE id=?",
                    error,Timestamp.from(now),c.job());
            repository.terminalEvent("restoration.failed",c.job(),Map.of("jobId",c.job(),"sourceAssetId",c.source(),
                    "errorCode",error,"terminalAt",now.toString()));
        }
    }

    public List<Timeout> timedOut() {
        return jdbc.query("SELECT job_id,attempt_number FROM processing_attempts WHERE status='PROCESSING' AND started_at<=? LIMIT 50",
                (r,n)->new Timeout(r.getObject(1,UUID.class),r.getInt(2)),Timestamp.from(clock.instant().minusSeconds(60)));
    }

    @Transactional
    public void assetGone(UUID assetId) {
        jdbc.update("UPDATE restoration_jobs SET source_available=false WHERE source_asset_id=? AND source_available=true",assetId);
        jdbc.update("UPDATE restoration_jobs SET result_available=false WHERE result_asset_id=? AND result_available=true",assetId);
    }
}
