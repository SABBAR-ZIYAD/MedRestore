package ma.medrestore.restoration;

import com.fasterxml.jackson.databind.JsonNode;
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
public class AssetClient {
    private final HttpClient client = HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(2)).build();
    private final ObjectMapper json;
    private final String baseUrl;
    private final String token;

    public AssetClient(ObjectMapper json,
                       @Value("${ASSET_SERVICE_URL:http://asset-service:8082}") String baseUrl,
                       @Value("${RESTORATION_SERVICE_TOKEN}") String token) {
        this.json = json;
        this.baseUrl = baseUrl;
        this.token = token;
    }

    public JsonNode source(UUID assetId, UUID ownerId) {
        return request("GET", "/internal/assets/" + assetId + "?ownerId=" + ownerId, HttpStatus.OK);
    }

    public JsonNode reserve(UUID assetId, UUID ownerId, UUID jobId) {
        return request("POST", "/internal/assets/" + assetId + "/reservations?ownerId=" + ownerId
                + "&jobId=" + jobId, HttpStatus.CREATED);
    }

    public void release(UUID assetId, UUID jobId) {
        request("DELETE", "/internal/assets/" + assetId + "/reservations/" + jobId, HttpStatus.NO_CONTENT);
    }

    private JsonNode request(String method, String path, HttpStatus expected) {
        HttpRequest request = HttpRequest.newBuilder(URI.create(baseUrl + path))
                .header("X-Service-Token", token).timeout(Duration.ofSeconds(10))
                .method(method, HttpRequest.BodyPublishers.noBody()).build();
        try {
            HttpResponse<String> response = client.send(request, HttpResponse.BodyHandlers.ofString());
            if (response.statusCode() == 404) throw new ResponseStatusException(HttpStatus.NOT_FOUND, "Source unavailable");
            if (response.statusCode() == 409) throw new ResponseStatusException(HttpStatus.CONFLICT, "Source reservation conflict");
            if (response.statusCode() != expected.value()
                    && !(expected == HttpStatus.CREATED && response.statusCode() == 200))
                throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE, "Asset service unavailable");
            return response.body().isBlank() ? com.fasterxml.jackson.databind.node.NullNode.getInstance() : json.readTree(response.body());
        } catch (ResponseStatusException e) {
            throw e;
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE, "Asset request interrupted");
        } catch (Exception e) {
            throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE, "Asset service unavailable");
        }
    }
}
