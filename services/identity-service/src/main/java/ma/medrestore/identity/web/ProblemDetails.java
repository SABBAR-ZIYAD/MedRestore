package ma.medrestore.identity.web;

import java.util.List;

public record ProblemDetails(String type, String title, int status, String detail, String instance,
                             String code, List<FieldError> errors) {
    public record FieldError(String field, String message) {}
}
