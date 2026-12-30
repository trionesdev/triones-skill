package __PACKAGE__.infrastructure.configuration.spring.handler;

import com.trionesdev.commons.exception.ErrorResponse;
import com.trionesdev.commons.exception.TrionesException;
import jakarta.servlet.http.HttpServletResponse;
import lombok.extern.slf4j.Slf4j;
import org.springframework.context.support.DefaultMessageSourceResolvable;
import org.springframework.http.HttpStatus;
import org.springframework.http.converter.HttpMessageNotReadableException;
import org.springframework.validation.BindException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import org.springframework.web.method.annotation.MethodArgumentTypeMismatchException;

/**
 * 业务异常与校验异常统一返回 HTTP 460 + {code, message}
 */
@Slf4j
@RestControllerAdvice
public class ApiExceptionHandler {
    private static final int BUSINESS_ERROR_STATUS = 460;

    @ExceptionHandler(TrionesException.class)
    public ErrorResponse handleTrionesException(HttpServletResponse response, TrionesException ex) {
        log.warn(ex.getMessage(), ex);
        return build(response, BUSINESS_ERROR_STATUS, ex.getCode(), ex.getMessage());
    }

    /**
     * MethodArgumentNotValidException 是 BindException 的子类，一并处理
     */
    @ExceptionHandler(BindException.class)
    public ErrorResponse handleBindException(HttpServletResponse response, BindException ex) {
        log.warn(ex.getMessage());
        String message = ex.getAllErrors().stream().findFirst()
                .map(DefaultMessageSourceResolvable::getDefaultMessage).orElse("参数错误");
        return build(response, BUSINESS_ERROR_STATUS, "ARGUMENT_VALIDATION_ERROR", message);
    }

    @ExceptionHandler({HttpMessageNotReadableException.class, MethodArgumentTypeMismatchException.class})
    public ErrorResponse handleUnreadable(HttpServletResponse response, Exception ex) {
        log.warn(ex.getMessage());
        return build(response, BUSINESS_ERROR_STATUS, "ARGUMENT_VALIDATION_ERROR", "参数格式错误");
    }

    @ExceptionHandler(Exception.class)
    public ErrorResponse handleException(HttpServletResponse response, Exception ex) {
        // 404、405、缺少参数等框架异常保留原状态码
        if (ex instanceof org.springframework.web.ErrorResponse springError) {
            int status = springError.getStatusCode().value();
            return build(response, status, "HTTP_" + status, springError.getBody().getDetail());
        }
        log.error(ex.getMessage(), ex);
        return build(response, HttpStatus.INTERNAL_SERVER_ERROR.value(), HttpStatus.INTERNAL_SERVER_ERROR.name(), "系统异常");
    }

    private ErrorResponse build(HttpServletResponse response, int status, String code, String message) {
        response.setStatus(status);
        return ErrorResponse.builder().code(code).message(message).build();
    }
}
