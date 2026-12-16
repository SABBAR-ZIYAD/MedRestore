package ma.medrestore.restoration;

import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;

@Component
@ConditionalOnProperty(name="restoration.recovery.enabled",havingValue="true",matchIfMissing=true)
public class RecoveryWorker {
    private final JobStateMachine machine;
    public RecoveryWorker(JobStateMachine machine){this.machine=machine;}
    @Scheduled(fixedDelay=10000)
    public void recover(){for(var timeout:machine.timedOut())machine.failed(timeout.job(),timeout.attemptNumber(),"PROCESSING_TIMEOUT",true);}
}
