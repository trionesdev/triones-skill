package __PACKAGE__.infrastructure.configuration.security;

import com.trionesdev.spring.security.ActorAuthoritiesResolver;
import org.apache.commons.lang3.StringUtils;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.security.core.authority.SimpleGrantedAuthority;

import java.util.List;

@Configuration
public class SecurityRoleConfiguration {
    /**
     * 框架默认不产生任何权限，把 JWT 中的角色映射为 ROLE_xxx 后 triones.security.rules 的 has_role 才能生效
     */
    @Bean
    public ActorAuthoritiesResolver actorAuthoritiesResolver() {
        return actor -> StringUtils.isBlank(actor.getRole())
                ? List.of()
                : List.of(new SimpleGrantedAuthority("ROLE_" + actor.getRole()));
    }
}
