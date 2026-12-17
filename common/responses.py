"""全站统一 JSON 响应结构。"""
from django.http import JsonResponse


def ok(data=None, message="操作成功"):
    return JsonResponse(
        {
            "status": True,
            "data": data if data is not None else {},
            "error": None,
            "errors": {},
            "message": message,
        }
    )


def fail(message="操作失败", errors=None, status=400):
    return JsonResponse(
        {
            "status": False,
            "data": {},
            "error": message,
            "errors": errors or {},
            "message": message,
        },
        status=status,
    )


def form_errors(form):
    """把 ModelForm 错误整理成 {字段: [错误信息]}。"""
    result = {}
    for field, messages in form.errors.items():
        result[field] = [str(message) for message in messages]
    if "__all__" in form.errors:
        result["__all__"] = [str(message) for message in form.errors["__all__"]]
    return result
