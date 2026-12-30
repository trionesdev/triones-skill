package __PACKAGE__.infrastructure.configuration.mybatisplus.handler;

import com.baomidou.mybatisplus.core.handlers.MetaObjectHandler;
import com.trionesdev.commons.context.actor.ActorContext;
import com.trionesdev.commons.context.actor.ActorRoleEnum;
import lombok.RequiredArgsConstructor;
import org.apache.commons.lang3.StringUtils;
import org.apache.ibatis.reflection.MetaObject;
import org.springframework.stereotype.Component;

import java.time.Instant;
import java.util.Objects;

/**
 * 审计字段填充：字段由 BasePO / BaseLogicPO / BaseLogicDelPO 提供
 */
@Component
@RequiredArgsConstructor
public class MPMetaObjectHandler implements MetaObjectHandler {
    private final ActorContext actorContext;

    private String operator() {
        String role = actorContext.getRole();
        if (Objects.equals(ActorRoleEnum.TENANT_MEMBER.name(), role)) {
            return actorContext.getMemberId();
        }
        if (Objects.equals(ActorRoleEnum.PERSONAL_USER.name(), role)) {
            return StringUtils.defaultIfBlank(actorContext.getMemberId(), actorContext.getUserId());
        }
        if (Objects.equals(ActorRoleEnum.BOSS_USER.name(), role)) {
            return actorContext.getUserId();
        }
        return actorContext.getActorId();
    }

    @Override
    public void insertFill(MetaObject metaObject) {
        Instant now = Instant.now();
        this.strictInsertFill(metaObject, "createdAt", Instant.class, now);
        this.strictInsertFill(metaObject, "createdBy", String.class, operator());
        this.strictInsertFill(metaObject, "updatedAt", Instant.class, now);
        this.strictInsertFill(metaObject, "updatedBy", String.class, operator());
        this.strictInsertFill(metaObject, "deleted", Boolean.class, false);
    }

    @Override
    public void updateFill(MetaObject metaObject) {
        this.strictUpdateFill(metaObject, "updatedAt", Instant.class, Instant.now());
        this.strictUpdateFill(metaObject, "updatedBy", String.class, operator());
    }
}
