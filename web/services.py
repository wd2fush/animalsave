"""业务公共逻辑：角色判断与操作日志。"""
from django.contrib.auth.models import User

from .models import AdoptionApplication, OperationLog


def is_admin(user):
    profile = getattr(user, "profile", None)
    return bool(user.is_authenticated and profile and profile.role == "admin")


def can_manage_archive(user):
    """动物种类、动物档案与 Excel 数据操作仅管理员可用。"""
    return is_admin(user)


def visible_applications(user):
    """管理员看到全部申请，普通用户只看到自己登记的申请。"""
    queryset = AdoptionApplication.objects.select_related("animal", "user")
    if is_admin(user):
        return queryset
    return queryset.filter(user=user)


def can_edit_application(user, instance):
    """管理员可操作全部，普通用户仅可操作自己的申请。"""
    if not user.is_authenticated:
        return False
    if is_admin(user):
        return True
    if not user.is_authenticated:
        return False
    # 新增申请时允许任何登录用户提交；编辑时仅限本人。
    return instance is None or instance.user_id == user.id


def restrict_application_form(form, user, instance=None):
    """普通用户不能修改审核状态与实际接走日期，二者均由管理员登记。"""
    if not is_admin(user):
        form.fields["status"].disabled = True
        form.fields["adopted_date"].disabled = True
        form.fields["status"].help_text = "状态由管理员审核，普通用户不可修改"
        form.fields["adopted_date"].help_text = "实际接走日期由管理员登记，普通用户不可修改"
        if instance is None:
            form.fields["status"].initial = "pending"
            form.fields["adopted_date"].initial = None
    return form


def log_action(request, action, model_name, object_desc, detail=""):
    ip = request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[0].strip()
    ip = ip or request.META.get("REMOTE_ADDR", "")
    OperationLog.objects.create(
        user=request.user if request.user.is_authenticated else None,
        action=action,
        model_name=model_name,
        object_desc=object_desc,
        detail=detail,
        ip=ip,
    )


def role_display(user):
    profile = getattr(user, "profile", None)
    if profile:
        return profile.get_role_display()
    return "管理员" if user.is_superuser else "普通用户"
