package __PACKAGE__.infrastructure.configuration.mybatisplus;

import com.baomidou.mybatisplus.extension.plugins.handler.TenantLineHandler;
import com.trionesdev.commons.context.actor.ActorContext;
import com.trionesdev.commons.context.actor.ActorRoleEnum;
import com.trionesdev.spring.boot.core.autoconfigure.AppProperties;
import lombok.RequiredArgsConstructor;
import net.sf.jsqlparser.expression.Expression;
import net.sf.jsqlparser.expression.NullValue;
import net.sf.jsqlparser.expression.StringValue;
import org.apache.commons.lang3.BooleanUtils;
import org.apache.commons.lang3.StringUtils;
import org.springframework.stereotype.Component;

import java.util.Objects;
import java.util.Set;

@RequiredArgsConstructor
@Component
public class TrionesTenantLineHandler implements TenantLineHandler {
    /**
     * 没有 tenant_id 列的平台级表。新增此类表时必须登记，否则 SQL 会因找不到列而报错
     */
    private static final Set<String> IGNORE_TABLES = Set.of(
    );

    private final AppProperties appProperties;
    private final ActorContext actorContext;

    @Override
    public Expression getTenantId() {
        if (BooleanUtils.isNotTrue(appProperties.getMultiTenant())) {
            return new StringValue("0");
        }
        // 无租户上下文时条件为 tenant_id = NULL，查不到任何数据，避免越租户读取
        return StringUtils.isBlank(actorContext.getTenantId()) ? new NullValue() : new StringValue(actorContext.getTenantId());
    }

    @Override
    public boolean ignoreTable(String tableName) {
        // 平台管理员跨租户操作，此时新增数据需自行设置 tenantId
        return Objects.equals(ActorRoleEnum.ADMIN_USER.name(), actorContext.getRole()) || IGNORE_TABLES.contains(tableName);
    }
}
