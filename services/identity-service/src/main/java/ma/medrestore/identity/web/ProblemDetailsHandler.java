package ma.medrestore.identity.web;

import jakarta.servlet.http.HttpServletRequest;
import jakarta.validation.ConstraintViolationException;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;

@RestControllerAdvice
public class ProblemDetailsHandler {
    @ExceptionHandler(ResponseStatusException.class)
    ResponseEntity<ProblemDetails> status(ResponseStatusException e, HttpServletRequest request) {
        int status = e.getStatusCode().value();
        String code = switch (status) { case 401 -> "INVALID_CREDENTIALS"; case 403 -> "FORBIDDEN"; case 409 -> "EMAIL_ALREADY_EXISTS"; default -> "VALIDATION_ERROR"; };
        return response(status, e.getReason() == null ? HttpStatus.valueOf(status).getReasonPhrase() : e.getReason(), code, request, List.of());
    }

    @ExceptionHandler(MethodArgumentNotValidException.class)
    ResponseEntity<ProblemDetails> validation(MethodArgumentNotValidException e, HttpServletRequest request) {
        var errors = e.getBindingResult().getFieldErrors().stream().map(x -> new ProblemDetails.FieldError(x.getField(), "Invalid value")).toList();
        return response(400, "Request validation failed", "VALIDATION_ERROR", request, errors);
    }

    @ExceptionHandler({ConstraintViolationException.class, IllegalArgumentException.class})
    ResponseEntity<ProblemDetails> badRequest(Exception e, HttpServletRequest request) {
        return response(400, "Request validation failed", "VALIDATION_ERROR", request, List.of());
    }

    private ResponseEntity<ProblemDetails> response(int status, String detail, String code, HttpServletRequest request, List<ProblemDetails.FieldError> errors) {
        return ResponseEntity.status(status).body(new ProblemDetails("about:blank", HttpStatus.valueOf(status).getReasonPhrase(), status, detail, request.getRequestURI(), code, errors));
    }
}
