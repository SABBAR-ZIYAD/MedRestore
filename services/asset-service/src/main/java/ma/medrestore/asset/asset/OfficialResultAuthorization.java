package ma.medrestore.asset.asset;

import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Component;
import org.springframework.web.server.ResponseStatusException;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.util.UUID;

@Component
public class OfficialResultAuthorization {
    private final HttpClient client = HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(2)).build();
    private final ObjectMapper json;
    private final String baseUrl;
    private final String token;

    public OfficialResultAuthorization(ObjectMapper json,
                                       @Value("${RESTORATION_SERVICE_URL:http://restoration-service:8083}") String baseUrl,
                                       @Value("${ASSET_SERVICE_TOKEN}") String token) {
        this.json = json;
        this.baseUrl = baseUrl;
        this.token = token;
    }

    public void require(UUID jobId, UUID resultId, UUID ownerId) {
        HttpRequest request = HttpRequest.newBuilder(URI.create(baseUrl + "/internal/restorations/" + jobId
                        + "/result-authorization?ownerId=" + ownerId + "&resultAssetId=" + resultId))
                .header("X-Service-Token", token).timeout(Duration.ofSeconds(10)).GET().build();
        try {
            HttpResponse<String> response = client.send(request, HttpResponse.BodyHandlers.ofString());
            if (response.statusCode() == 404) throw new ResponseStatusException(HttpStatus.NOT_FOUND, "Result unavailable");
            if (response.statusCode() != 200) throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE, "Result authority unavailable");
            var body = json.readTree(response.body());
            if (!resultId.toString().equals(body.path("resultAssetId").asText())
                    || !jobId.toString().equals(body.path("jobId").asText()))
                throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE, "Invalid result authority response");
        } catch (ResponseStatusException e) {
            throw e;
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE, "Result authority interrupted");
        } catch (Exception e) {
            throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE, "Result authority unavailable");
        }
    }
}
