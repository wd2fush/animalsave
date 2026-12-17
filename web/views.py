"""视图层：页面渲染与 Ajax JSON 接口。"""
import hashlib
import io
import json
import random
from datetime import date, datetime
from functools import wraps

from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.db.models import Count, Q
from django.db.models.functions import TruncMonth
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods
from openpyxl import Workbook, load_workbook
from PIL import Image, ImageDraw, ImageFont

from common.pagination import Pagination
from common.responses import fail, form_errors, ok

from .forms import AdoptionApplicationForm, AnimalCategoryForm, AnimalForm, RegisterForm
from .models import AdoptionApplication, Animal, AnimalCategory, OperationLog
from .services import (
    can_edit_application,
    can_manage_archive,
    is_admin,
    log_action,
    restrict_application_form,
    role_display,
    visible_applications,
)

CAPTCHA_CHARS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def json_rows(rows):
    """按主键组织行数据，交给模板 json_script 直接序列化为对象。"""
    return {str(row["id"]): row for row in rows}


def to_date(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if value in (None, ""):
        return None
    text = str(value).strip().replace("/", "-")
    for fmt in ("%Y-%m-%d", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def normalize_choice(value, choices, default=""):
    """Excel 导入时把中文选项名或英文编码统一转成模型存储值。"""
    text = str(value or "").strip()
    if not text:
        return default
    for code, label in choices:
        if text == label or text.lower() == code.lower():
            return code
    return default


def find_header_row(raw_rows, aliases, required):
    """在前 8 行内查找表头行：列名按别名精确匹配（忽略空格/大小写）。

    返回 (表头行索引, {标准字段: 列序号})，找不到返回 (None, {})。
    """
    def norm(text):
        return "".join(str(text or "").split()).lower()

    normalized_aliases = {
        field: {norm(name) for name in names} for field, names in aliases.items()
    }
    for index, row in enumerate(raw_rows[:8]):
        columns = {}
        for col_index, cell in enumerate(row):
            key = norm(cell)
            if not key:
                continue
            for field, names in normalized_aliases.items():
                if key in names and field not in columns:
                    columns[field] = col_index
        if all(field in columns for field in required):
            return index, columns
    return None, {}


def parse_import_rows(request):
    """读取上传的 Excel，返回 (raw_rows, error_response)。"""
    uploaded = request.FILES.get("file")
    if not uploaded:
        return None, fail("请选择 Excel 文件", {"file": ["请选择 Excel 文件"]})
    if not uploaded.name.lower().endswith((".xlsx", ".xlsm")):
        return None, fail("仅支持 .xlsx / .xlsm 文件", {"file": ["文件格式不正确"]})
    try:
        workbook = load_workbook(uploaded, read_only=True, data_only=True)
        raw_rows = list(workbook.active.iter_rows(values_only=True))
    except Exception as exc:
        return None, fail(f"文件解析失败：{exc}", {"file": ["文件解析失败"]})
    if not raw_rows:
        return None, fail("Excel 内容为空", {"file": ["Excel 内容为空"]})
    return raw_rows, None


def detect_sheet_kind(raw_rows):
    """根据表头自动判断 Excel 类型：species（种类）/ animal（动物）/ None。"""
    def norm(text):
        return "".join(str(text or "").split()).lower()

    for row in raw_rows[:8]:
        cells = {norm(cell) for cell in row if cell is not None}
        if "档案编号" in cells or "动物昵称" in cells:
            return "animal"
        if "种类编码" in cells or ("种类名称" in cells and "种类说明" in cells):
            return "species"
    return None


# ---------------------------------------------------------------- 认证与验证码

def login_view(request):
    if request.method == "GET":
        return render(request, "accounts/login.html", {"next": request.GET.get("next", "")})

    captcha = request.POST.get("captcha", "").strip().upper()
    expected = request.session.get("captcha_code", "").upper()
    if not captcha or not expected or captcha != expected:
        return fail("验证码不正确", {"captcha": ["验证码不正确"]})

    username = request.POST.get("username", "").strip()
    password = request.POST.get("password", "")
    if not username:
        return fail("请输入用户名", {"username": ["请输入用户名"]})
    if not User.objects.filter(username=username).exists():
        return fail("该账号不存在，请先注册", {"username": ["该账号不存在，请先注册"]})
    user = authenticate(request, username=username, password=password)
    if user is None:
        return fail("用户名或密码错误", {"password": ["用户名或密码错误"]})

    login(request, user)
    request.session.pop("captcha_code", None)
    target = request.POST.get("next", "") or "/dashboard/"
    if not target.startswith("/") or target.startswith("//"):
        target = "/dashboard/"
    return ok({"redirect": target}, "登录成功")


def register_view(request):
    if request.method == "GET":
        return render(request, "accounts/register.html")

    captcha = request.POST.get("captcha", "").strip().upper()
    expected = request.session.get("captcha_code", "").upper()
    if not captcha or not expected or captcha != expected:
        return fail("验证码不正确", {"captcha": ["验证码不正确"]})

    form = RegisterForm(request.POST)
    if not form.is_valid():
        return fail("注册信息有误，请检查后重试", form_errors(form))

    cleaned = form.cleaned_data
    try:
        # post_save 信号会自动创建 UserProfile（默认 staff），这里只补全额外字段
        user = User.objects.create_user(
            username=cleaned["username"],
            password=cleaned["password"],
        )
        profile = user.profile
        profile.role = "staff"
        profile.phone = cleaned.get("phone", "")
        profile.save(update_fields=["role", "phone"])
    except Exception:
        # 并发下用户名可能被占用，回退为字段错误
        return fail("注册失败，请稍后重试", {"username": ["该用户名已被注册"]})

    # 注册即登录，直接进入工作台
    login(request, user)
    request.session.pop("captcha_code", None)
    return ok({"redirect": "/dashboard/"}, "注册成功，欢迎加入 PawHaven")


@require_http_methods(["GET"])
def captcha_view(request):
    code = "".join(random.choice(CAPTCHA_CHARS) for _ in range(4))
    request.session["captcha_code"] = code

    image = Image.new("RGB", (124, 42), (242, 246, 250))
    draw = ImageDraw.Draw(image)
    for _ in range(7):
        draw.line(
            (random.randint(0, 124), random.randint(0, 42),
             random.randint(0, 124), random.randint(0, 42)),
            fill=(195, 205, 220),
            width=1,
        )
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 24)
    except OSError:
        try:
            font = ImageFont.load_default(size=24)
        except TypeError:
            font = ImageFont.load_default()
    for index, char in enumerate(code):
        draw.text((10 + index * 28, random.randint(4, 9)), char, font=font, fill=(37, 78, 132))

    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    response = HttpResponse(buffer.getvalue(), content_type="image/png")
    response["Cache-Control"] = "no-store, no-cache, must-revalidate"
    return response


@require_http_methods(["POST"])
def logout_view(request):
    logout(request)
    return redirect("/login/")


def admin_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not is_admin(request.user):
            return fail("仅管理员可执行此操作", status=403)
        return view_func(request, *args, **kwargs)

    return wrapper


# ---------------------------------------------------------------- 首页看板

def dashboard_view(request):
    authenticated = request.user.is_authenticated
    if authenticated:
        applications = visible_applications(request.user)
        scope = "全部申请" if is_admin(request.user) else "我的申请"
        role_name = role_display(request.user)
        form = restrict_application_form(AdoptionApplicationForm(), request.user)
    else:
        # 游客访问门户首页：不查询任何领养申请（避免暴露领养人隐私），只展示公开动物档案
        applications = AdoptionApplication.objects.none()
        scope = "申请"
        role_name = "访客"
        form = None
    context = {
        "animal_count": Animal.objects.count(),
        "category_count": AnimalCategory.objects.count(),
        "application_count": applications.count(),
        "pending_count": applications.filter(status="pending").count(),
        "approved_count": applications.filter(status="approved").count(),
        "recent_applications": applications.order_by("-id")[:6],
        "featured_animals": (
            list(Animal.objects.exclude(image="").exclude(image__isnull=True).order_by("id")[:4])
            if not authenticated else []
        ),
        "role_name": role_name,
        "application_scope": scope,
        "is_admin": is_admin(request.user),
        "authenticated": authenticated,
        "form": form,
    }
    return render(request, "web/dashboard.html", context)


# ---------------------------------------------------------------- 动物种类

def species_list(request):
    keyword = request.GET.get("keyword", "").strip()
    queryset = AnimalCategory.objects.all()
    if keyword:
        queryset = queryset.filter(Q(name__icontains=keyword) | Q(code__icontains=keyword))
    pagination = Pagination(request.GET.get("page"), queryset.count(), "/species/", {"keyword": keyword}, 8)
    page_items = queryset[pagination.start:pagination.end]
    rows = [
        {"id": item.id, "name": item.name, "code": item.code, "description": item.description}
        for item in page_items
    ]
    return render(
        request,
        "web/species_list.html",
        {
            "items": page_items,
            "rows_json": json_rows(rows),
            "pagination": pagination,
            "keyword": keyword,
            "form": AnimalCategoryForm(),
            "can_manage": can_manage_archive(request.user),
        },
    )


@admin_required
@require_http_methods(["POST"])
def species_save(request, pk=None):
    instance = get_object_or_404(AnimalCategory, pk=pk) if pk else None
    form = AnimalCategoryForm(request.POST, instance=instance)
    if not form.is_valid():
        return fail("请检查表单内容", form_errors(form))
    obj = form.save()
    log_action(request, "编辑" if instance else "新增", "动物种类", obj.name)
    return ok({"id": obj.id}, "种类已保存")


@admin_required
@require_http_methods(["POST"])
def species_delete(request, pk):
    obj = get_object_or_404(AnimalCategory, pk=pk)
    name = obj.name
    obj.delete()
    log_action(request, "删除", "动物种类", name)
    return ok({}, "种类已删除")


@admin_required
@require_http_methods(["POST"])
def species_import(request):
    """Excel 批量导入动物种类：名称或编码重复自动跳过。自动识别表格类型。"""
    raw_rows, error = parse_import_rows(request)
    if error:
        return error
    if detect_sheet_kind(raw_rows) == "animal":
        return _import_animals(request, raw_rows)
    return _import_species(request, raw_rows)


def _import_species(request, raw_rows):
    """导入动物种类的具体逻辑。"""
    aliases = {
        "name": ["种类名称", "名称", "种类"],
        "code": ["种类编码", "编码"],
        "description": ["种类说明", "说明", "描述"],
    }
    header_index, columns = find_header_row(raw_rows, aliases, ("name", "code"))
    if header_index is None:
        first_row = [str(cell).strip() if cell is not None else "" for cell in raw_rows[0]]
        return fail(
            f"未找到表头行，需包含「种类名称」和「种类编码」两列（当前首行：{'、'.join(first_row)}）",
            {"file": ["表头缺少必填列"]},
        )

    created = skipped = 0
    errors = []
    for row_number, row in enumerate(raw_rows[header_index + 1:], start=header_index + 2):
        values = {}
        for field, col_index in columns.items():
            value = row[col_index] if col_index < len(row) else None
            values[field] = "" if value is None else str(value).strip()
        name = values.get("name", "")
        code = values.get("code", "").upper()
        if not name or not code:
            errors.append(f"第 {row_number} 行：种类名称或编码为空")
            continue
        if (
            AnimalCategory.objects.filter(name__iexact=name).exists()
            or AnimalCategory.objects.filter(code__iexact=code).exists()
        ):
            skipped += 1
            continue
        AnimalCategory.objects.create(
            name=name,
            code=code,
            description=values.get("description", ""),
        )
        created += 1

    log_action(request, "导入", "动物种类", f"新增 {created} 条，跳过重复 {skipped} 条")
    message = f"导入完成：新增 {created} 条，跳过重复 {skipped} 条"
    if errors:
        message += f"，失败 {len(errors)} 条"
    return ok({"created": created, "skipped": skipped, "errors": errors}, message)


@admin_required
@require_http_methods(["GET"])
def species_template(request):
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "导入模板"
    sheet.append(["种类名称", "种类编码", "种类说明"])
    sheet.append(["犬", "CAT-DOG", "犬类动物"])
    sheet.append(["猫", "CAT-CAT", "猫科动物"])
    buffer = io.BytesIO()
    workbook.save(buffer)
    response = HttpResponse(
        buffer.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = 'attachment; filename="species_import_template.xlsx"'
    return response


# ---------------------------------------------------------------- 动物档案

def animal_list(request):
    keyword = request.GET.get("keyword", "").strip()
    queryset = Animal.objects.select_related("category").all()
    if keyword:
        queryset = queryset.filter(
            Q(name__icontains=keyword)
            | Q(archive_code__icontains=keyword)
            | Q(breed__icontains=keyword)
            | Q(foster_location__icontains=keyword)
        )
    pagination = Pagination(request.GET.get("page"), queryset.count(), "/animals/", {"keyword": keyword}, 8)
    page_items = queryset[pagination.start:pagination.end]
    rows = [
        {
            "id": item.id,
            "name": item.name,
            "archive_code": item.archive_code,
            "category": item.category_id,
            "category_name": item.category.name,
            "breed": item.breed,
            "gender": item.gender,
            "health_status": item.health_status,
            "intake_date": item.intake_date.isoformat() if item.intake_date else "",
            "age_months": item.age_months,
            "foster_location": item.foster_location,
            "image": item.image.url if item.image else "",
            "remark": item.remark,
        }
        for item in page_items
    ]
    return render(
        request,
        "web/animal_list.html",
        {
            "items": page_items,
            "rows_json": json_rows(rows),
            "pagination": pagination,
            "keyword": keyword,
            "form": AnimalForm(),
            "can_manage": can_manage_archive(request.user),
        },
    )


@admin_required
@require_http_methods(["POST"])
def animal_save(request, pk=None):
    instance = get_object_or_404(Animal, pk=pk) if pk else None
    form = AnimalForm(request.POST, request.FILES, instance=instance)
    if not form.is_valid():
        return fail("请检查表单内容", form_errors(form))
    obj = form.save()
    log_action(request, "编辑" if instance else "新增", "动物档案", obj.name)
    return ok({"id": obj.id}, "档案已保存")


@admin_required
@require_http_methods(["POST"])
def animal_delete(request, pk):
    obj = get_object_or_404(Animal, pk=pk)
    name = obj.name
    obj.delete()
    log_action(request, "删除", "动物档案", name)
    return ok({}, "档案已删除")


@admin_required
@require_http_methods(["POST"])
def animal_import(request):
    """Excel 批量导入动物档案。自动识别表格类型，兼容旧版缓存 JS 发错接口。"""
    raw_rows, error = parse_import_rows(request)
    if error:
        return error
    if detect_sheet_kind(raw_rows) == "species":
        return _import_species(request, raw_rows)
    return _import_animals(request, raw_rows)


def _import_animals(request, raw_rows):
    """导入动物档案的具体逻辑。"""
    aliases = {
        "name": ["动物昵称", "昵称", "名称"],
        "archive_code": ["档案编号", "编号"],
        "category": ["种类名称", "种类"],
        "breed": ["品种特征", "品种"],
        "gender": ["性别"],
        "health_status": ["健康状态", "健康"],
        "intake_date": ["救助日期"],
        "age_months": ["月龄"],
        "foster_location": ["寄养位置", "寄养"],
        "remark": ["备注"],
    }
    header_index, columns = find_header_row(
        raw_rows, aliases, ("name", "archive_code", "category")
    )
    if header_index is None:
        first_row = [str(cell).strip() if cell is not None else "" for cell in raw_rows[0]]
        return fail(
            f"未找到表头行，需包含「动物昵称」「档案编号」「种类名称」三列（当前首行：{'、'.join(first_row)}）",
            {"file": ["表头缺少必填列"]},
        )

    category_cache = {category.name: category for category in AnimalCategory.objects.all()}
    created = skipped = 0
    errors = []
    for row_number, row in enumerate(raw_rows[header_index + 1:], start=header_index + 2):
        values = {}
        for field, col_index in columns.items():
            value = row[col_index] if col_index < len(row) else None
            values[field] = "" if value is None else str(value).strip()

        name = values.get("name", "")
        code = values.get("archive_code", "").upper()
        category_name = values.get("category", "")
        if not name or not code:
            errors.append(f"第 {row_number} 行：动物昵称或档案编号为空")
            continue
        if not category_name:
            errors.append(f"第 {row_number} 行：种类名称为空")
            continue
        if Animal.objects.filter(archive_code__iexact=code).exists():
            skipped += 1
            continue

        category = category_cache.get(category_name)
        if category is None:
            digest = hashlib.md5(category_name.encode("utf-8")).hexdigest()[:6].upper()
            category, _ = AnimalCategory.objects.get_or_create(
                name=category_name,
                defaults={"code": f"CAT-{digest}"},
            )
            category_cache[category_name] = category

        try:
            age = int(float(values.get("age_months", "1") or 1))
        except ValueError:
            age = 1
        Animal.objects.create(
            name=name,
            archive_code=code,
            category=category,
            breed=values.get("breed", ""),
            gender=normalize_choice(values.get("gender"), Animal.GENDER_CHOICES, "unknown"),
            health_status=normalize_choice(
                values.get("health_status"), Animal.HEALTH_CHOICES, "unknown"
            ),
            intake_date=to_date(values.get("intake_date")),
            age_months=max(age, 1),
            foster_location=values.get("foster_location", ""),
            remark=values.get("remark", ""),
        )
        created += 1

    log_action(request, "导入", "动物档案", f"新增 {created} 条，跳过 {skipped} 条")
    message = f"导入完成：新增 {created} 条，跳过重复 {skipped} 条"
    if errors:
        message += f"，失败 {len(errors)} 条"
    return ok({"created": created, "skipped": skipped, "errors": errors}, message)


@admin_required
@require_http_methods(["GET"])
def animal_export(request):
    keyword = request.GET.get("keyword", "").strip()
    queryset = Animal.objects.select_related("category").all()
    if keyword:
        queryset = queryset.filter(
            Q(name__icontains=keyword)
            | Q(archive_code__icontains=keyword)
            | Q(breed__icontains=keyword)
            | Q(foster_location__icontains=keyword)
        )
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "动物档案"
    sheet.append(
        ["动物昵称", "档案编号", "种类名称", "品种特征", "性别", "健康状态", "救助日期", "月龄", "寄养位置", "备注"]
    )
    for item in queryset:
        sheet.append(
            [
                item.name,
                item.archive_code,
                item.category.name,
                item.breed,
                item.get_gender_display(),
                item.get_health_status_display(),
                item.intake_date.isoformat() if item.intake_date else "",
                item.age_months,
                item.foster_location,
                item.remark,
            ]
        )
    buffer = io.BytesIO()
    workbook.save(buffer)
    response = HttpResponse(
        buffer.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = 'attachment; filename="animal_export.xlsx"'
    return response


@admin_required
@require_http_methods(["GET"])
def animal_template(request):
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "导入模板"
    sheet.append(
        ["动物昵称", "档案编号", "种类名称", "品种特征", "性别", "健康状态", "救助日期", "月龄", "寄养位置", "备注"]
    )
    sheet.append(["豆豆", "PAW-DEMO-001", "犬", "中华田园犬", "公", "健康", "2026-01-15", 8, "A 区 03 号", "示例数据"])
    sheet.append(["橘子", "PAW-DEMO-002", "猫", "橘猫", "母", "健康", "2026-01-16", 5, "B 区 01 号", "示例数据"])
    buffer = io.BytesIO()
    workbook.save(buffer)
    response = HttpResponse(
        buffer.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = 'attachment; filename="animal_import_template.xlsx"'
    return response


# ---------------------------------------------------------------- 领养申请

def adoption_list(request):
    keyword = request.GET.get("keyword", "").strip()
    status_filter = request.GET.get("status", "").strip()
    queryset = visible_applications(request.user)
    if keyword:
        queryset = queryset.filter(
            Q(animal__name__icontains=keyword)
            | Q(animal__archive_code__icontains=keyword)
            | Q(user__username__icontains=keyword)
            | Q(adopter_name__icontains=keyword)
            | Q(adopter_phone__icontains=keyword)
            | Q(reason__icontains=keyword)
        )
    if status_filter in dict(AdoptionApplication.STATUS_CHOICES):
        queryset = queryset.filter(status=status_filter)
    pagination = Pagination(
        request.GET.get("page"),
        queryset.count(),
        "/adoptions/",
        {"keyword": keyword, "status": status_filter},
        8,
    )
    page_items = queryset[pagination.start:pagination.end]
    rows = [
        {
            "id": item.id,
            "animal": item.animal_id,
            "animal_name": item.animal.name,
            "user_name": item.user.username,
            "adopter_name": item.adopter_name,
            "adopter_age": item.adopter_age,
            "adopter_gender": item.adopter_gender,
            "adopter_phone": item.adopter_phone,
            "apply_date": item.apply_date.isoformat(),
            "follow_up_date": item.follow_up_date.isoformat(),
            "adopted_date": item.adopted_date.isoformat() if item.adopted_date else "",
            "status": item.status,
            "status_display": item.get_status_display(),
            "reason": item.reason,
        }
        for item in page_items
    ]
    return render(
        request,
        "web/adoption_list.html",
        {
            "items": page_items,
            "rows_json": json_rows(rows),
            "pagination": pagination,
            "keyword": keyword,
            "status_filter": status_filter,
            "status_choices": AdoptionApplication.STATUS_CHOICES,
            "form": restrict_application_form(AdoptionApplicationForm(), request.user),
            "is_admin": is_admin(request.user),
        },
    )


@require_http_methods(["POST"])
def adoption_save(request, pk=None):
    instance = get_object_or_404(AdoptionApplication, pk=pk) if pk else None
    if not can_edit_application(request.user, instance):
        return fail("只能修改自己登记的申请", status=403)
    form = restrict_application_form(
        AdoptionApplicationForm(request.POST, instance=instance), request.user, instance
    )
    if not form.is_valid():
        return fail("请检查表单内容", form_errors(form))
    obj = form.save(commit=False)
    if not instance:
        obj.user = request.user
    obj.save()
    log_action(request, "编辑" if instance else "新增", "领养申请", str(obj.animal))
    return ok({"id": obj.id}, "申请已保存")


@require_http_methods(["POST"])
def adoption_delete(request, pk):
    obj = get_object_or_404(AdoptionApplication, pk=pk)
    if not can_edit_application(request.user, obj):
        return fail("只能删除自己登记的申请", status=403)
    desc = str(obj)
    obj.delete()
    log_action(request, "删除", "领养申请", desc)
    return ok({}, "申请已删除")


# ---------------------------------------------------------------- 批量删除

def parse_ids(request):
    """从 POST 表单解析出去重后的正整数主键列表。"""
    result = []
    for raw in request.POST.getlist("ids"):
        try:
            value = int(raw)
        except (TypeError, ValueError):
            continue
        if value > 0 and value not in result:
            result.append(value)
    return result


@admin_required
@require_http_methods(["POST"])
def species_batch_delete(request):
    ids = parse_ids(request)
    if not ids:
        return fail("请先选择要删除的种类")
    queryset = AnimalCategory.objects.filter(id__in=ids)
    count = queryset.count()
    queryset.delete()
    log_action(request, "批量删除", "动物种类", f"{count} 个种类", detail=f"IDs: {ids}")
    return ok({"deleted": count}, f"已删除 {count} 个种类")


@admin_required
@require_http_methods(["POST"])
def animal_batch_delete(request):
    ids = parse_ids(request)
    if not ids:
        return fail("请先选择要删除的档案")
    queryset = Animal.objects.filter(id__in=ids)
    count = queryset.count()
    queryset.delete()
    log_action(request, "批量删除", "动物档案", f"{count} 份档案", detail=f"IDs: {ids}")
    return ok({"deleted": count}, f"已删除 {count} 份动物档案")


@require_http_methods(["POST"])
def adoption_batch_delete(request):
    ids = parse_ids(request)
    if not ids:
        return fail("请先选择要删除的申请")
    # 先按可见范围过滤，普通用户只能删自己登记的申请
    allowed_ids = list(
        visible_applications(request.user).filter(id__in=ids).values_list("id", flat=True)
    )
    count = len(allowed_ids)
    if count:
        AdoptionApplication.objects.filter(id__in=allowed_ids).delete()
        log_action(request, "批量删除", "领养申请", f"{count} 条申请", detail=f"IDs: {allowed_ids}")
    return ok({"deleted": count}, f"已删除 {count} 条领养申请")


# ---------------------------------------------------------------- 统计与日志

RECENT_LOG_LIMIT = 100  # 操作日志仅展示最近 N 条


def statistics_view(request):
    return render(request, "web/statistics.html")


@require_http_methods(["GET"])
def statistics_data(request):
    try:
        months = int(request.GET.get("months", 6))
    except ValueError:
        months = 6
    months = months if months in (3, 6, 12) else 6
    today = date.today()
    year, month = today.year, today.month - months + 1
    while month <= 0:
        year -= 1
        month += 12
    start = date(year, month, 1)

    category_rows = (
        Animal.objects.values("category__name").annotate(total=Count("id")).order_by("-total")
    )
    category_data = [{"name": row["category__name"], "value": row["total"]} for row in category_rows]

    status_map = dict(AdoptionApplication.STATUS_CHOICES)
    status_rows = AdoptionApplication.objects.values("status").annotate(total=Count("id"))
    status_data = [
        {"name": status_map.get(row["status"], row["status"]), "value": row["total"]}
        for row in status_rows
    ]

    month_rows = (
        AdoptionApplication.objects.filter(apply_date__gte=start)
        .annotate(month=TruncMonth("apply_date"))
        .values("month")
        .annotate(total=Count("id"))
        .order_by("month")
    )
    month_counter = {}
    for row in month_rows:
        key = row["month"]
        if isinstance(key, datetime):
            key = key.date()
        if isinstance(key, date):
            month_counter[(key.year, key.month)] = row["total"]

    trend_labels, trend_values = [], []
    current_year, current_month = start.year, start.month
    for _ in range(months):
        trend_labels.append(f"{current_year}-{current_month:02d}")
        trend_values.append(month_counter.get((current_year, current_month), 0))
        current_month += 1
        if current_month > 12:
            current_month = 1
            current_year += 1

    return ok(
        {
            "category": category_data,
            "status": status_data,
            "trend": {"labels": trend_labels, "values": trend_values},
            "summary": {
                "animal_total": Animal.objects.count(),
                "application_total": AdoptionApplication.objects.count(),
                "pending_total": AdoptionApplication.objects.filter(status="pending").count(),
                "animal_today": Animal.objects.filter(created_at__date=today).count(),
                "application_today": AdoptionApplication.objects.filter(
                    created_at__date=today
                ).count(),
            },
        }
    )


@admin_required
def operation_log_list(request):
    keyword = request.GET.get("keyword", "").strip()
    queryset = OperationLog.objects.select_related("user").all()
    if keyword:
        queryset = queryset.filter(
            Q(user__username__icontains=keyword)
            | Q(model_name__icontains=keyword)
            | Q(object_desc__icontains=keyword)
        )
    # 仅展示最近 100 条（模型按 -id 排序），避免日志无限增长拖慢页面
    recent_logs = list(queryset[:RECENT_LOG_LIMIT])
    total = len(recent_logs)
    pagination = Pagination(
        request.GET.get("page"), total, "/logs/", {"keyword": keyword}, 12
    )
    return render(
        request,
        "web/log_list.html",
        {
            "logs": recent_logs[pagination.start:pagination.end],
            "pagination": pagination,
            "keyword": keyword,
        },
    )


def health_check(request):
    return JsonResponse({"status": True, "message": "ok"})
