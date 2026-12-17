"""访问控制中间件：首页门户公开，其余页面未登录统一跳转登录页。"""
from urllib.parse import quote

from django.http import JsonResponse

# 精确放行的路径：门户首页允许游客直接访问
WHITE_LIST_EXACT = (
    "/",
    "/dashboard/",
)

# 前缀放行：认证相关与静态资源
WHITE_LIST_PREFIXES = (
    "/login/",
    "/register/",
    "/captcha/",
    "/static/",
    "/media/",
    "/favicon.ico",
    "/admin/login/",
)


class LoginRequiredMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path
        if path in WHITE_LIST_EXACT or any(path.startswith(prefix) for prefix in WHITE_LIST_PREFIXES):
            return self.get_response(request)

        if not request.user.is_authenticated:
            if path.startswith("/api/") or request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return JsonResponse(
                    {
                        "status": False,
                        "data": {},
                        "error": "登录状态已失效，请重新登录",
                        "errors": {},
                        "message": "登录状态已失效，请重新登录",
                    },
                    status=401,
                )
            return redirect_to_login(path)

        return self.get_response(request)


def redirect_to_login(path):
    from django.shortcuts import redirect

    return redirect(f"/login/?next={quote(path)}")
