package __PACKAGE__.infrastructure.configuration.swagger;

import io.swagger.v3.oas.models.info.Info;
import io.swagger.v3.oas.models.security.SecurityRequirement;
import io.swagger.v3.oas.models.security.SecurityScheme;
import org.springdoc.core.models.GroupedOpenApi;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

import static org.springframework.http.HttpHeaders.AUTHORIZATION;

@Configuration
public class SwaggerConfiguration {
    @Bean
    public GroupedOpenApi tenantApi() {
        return group("tenant", "__TITLE__ Tenant API");
    }

    @Bean
    public GroupedOpenApi adminApi() {
        return group("admin", "__TITLE__ Admin API");
    }

    private GroupedOpenApi group(String side, String title) {
        return GroupedOpenApi.builder()
                .group(side)
                .pathsToMatch("/" + side + "-api/**")
                .packagesToScan("__PACKAGE__.rest." + side)
                .addOpenApiCustomizer(openApi -> openApi
                        .info(new Info().title(title))
                        .schemaRequirement(AUTHORIZATION, new SecurityScheme()
                                .type(SecurityScheme.Type.APIKEY)
                                .in(SecurityScheme.In.HEADER)
                                .name(AUTHORIZATION))
                        .addSecurityItem(new SecurityRequirement().addList(AUTHORIZATION)))
                .build();
    }
}
