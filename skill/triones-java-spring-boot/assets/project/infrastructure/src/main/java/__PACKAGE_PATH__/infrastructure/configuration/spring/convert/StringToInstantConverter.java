package __PACKAGE__.infrastructure.configuration.spring.convert;

import org.apache.commons.lang3.StringUtils;
import org.springframework.core.convert.converter.Converter;

import java.time.Instant;

/**
 * 查询参数中的时间为毫秒时间戳
 */
public class StringToInstantConverter implements Converter<String, Instant> {
    @Override
    public Instant convert(String source) {
        return StringUtils.isBlank(source) ? null : Instant.ofEpochMilli(Long.parseLong(source));
    }
}
