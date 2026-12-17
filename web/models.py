"""流浪动物救助站系统数据模型。"""
from datetime import date

from django.contrib.auth.models import User
from django.db import models


class UserProfile(models.Model):
    ROLE_CHOICES = (
        ("admin", "管理员"),
        ("staff", "普通用户"),
    )
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    role = models.CharField("角色", max_length=10, choices=ROLE_CHOICES, default="staff")
    phone = models.CharField("联系电话", max_length=20, blank=True, default="")

    class Meta:
        verbose_name = "用户资料"
        verbose_name_plural = "用户资料"

    def __str__(self):
        return f"{self.user.username} - {self.get_role_display()}"


class AnimalCategory(models.Model):
    """动物种类：犬、猫、兔等基础分类数据。"""

    name = models.CharField("种类名称", max_length=40, unique=True)
    code = models.CharField("种类编码", max_length=20, unique=True)
    description = models.TextField("种类说明", blank=True, default="")
    created_at = models.DateTimeField("创建时间", auto_now_add=True)

    class Meta:
        verbose_name = "动物种类"
        verbose_name_plural = "动物种类"
        ordering = ["id"]

    def __str__(self):
        return self.name


class Animal(models.Model):
    """救助动物档案：含照片、性别、健康状态、月龄、寄养位置等资料。"""

    GENDER_CHOICES = (
        ("unknown", "未知"),
        ("male", "公"),
        ("female", "母"),
    )
    HEALTH_CHOICES = (
        ("unknown", "未知"),
        ("healthy", "健康"),
        ("observation", "观察中"),
        ("treatment", "治疗中"),
        ("recovery", "康复中"),
        ("special", "需特殊照护"),
    )

    name = models.CharField("动物昵称", max_length=80)
    archive_code = models.CharField("档案编号", max_length=40, unique=True)
    category = models.ForeignKey(
        AnimalCategory, on_delete=models.CASCADE, verbose_name="动物种类"
    )
    breed = models.CharField("品种特征", max_length=60, blank=True, default="")
    gender = models.CharField(
        "性别", max_length=10, choices=GENDER_CHOICES, default="unknown", blank=True
    )
    health_status = models.CharField(
        "健康状态", max_length=12, choices=HEALTH_CHOICES, default="unknown", blank=True
    )
    intake_date = models.DateField("救助日期", null=True, blank=True)
    age_months = models.PositiveIntegerField("月龄", default=1)
    foster_location = models.CharField("寄养位置", max_length=80, blank=True, default="")
    image = models.ImageField("动物照片", upload_to="animals/%Y/%m/", blank=True, null=True)
    remark = models.TextField("备注", blank=True, default="")
    created_at = models.DateTimeField("创建时间", auto_now_add=True)
    updated_at = models.DateTimeField("更新时间", auto_now=True)

    class Meta:
        verbose_name = "动物档案"
        verbose_name_plural = "动物档案"
        ordering = ["-id"]

    def __str__(self):
        return f"{self.name} ({self.archive_code})"


class AdoptionApplication(models.Model):
    """领养申请：业务记录，自动关联当前登录用户。"""

    STATUS_CHOICES = (
        ("pending", "待审核"),
        ("approved", "已通过"),
        ("adopted", "已接走"),
        ("rejected", "已拒绝"),
    )

    animal = models.ForeignKey(Animal, on_delete=models.CASCADE, verbose_name="申请动物")
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="登记人")
    adopter_name = models.CharField("领养人姓名", max_length=40, default="")
    adopter_age = models.PositiveIntegerField("领养人年龄", null=True, blank=True)
    adopter_gender = models.CharField(
        "领养人性别",
        max_length=10,
        choices=(("male", "男"), ("female", "女"), ("other", "其他")),
        blank=True,
        default="",
    )
    adopter_phone = models.CharField("联系电话", max_length=20, default="")
    apply_date = models.DateField("申请日期", default=date.today)
    follow_up_date = models.DateField("回访日期")
    adopted_date = models.DateField("实际接走日期", null=True, blank=True)
    status = models.CharField("状态", max_length=10, choices=STATUS_CHOICES, default="pending")
    reason = models.CharField("领养理由", max_length=200, blank=True, default="")
    created_at = models.DateTimeField("创建时间", auto_now_add=True)

    class Meta:
        verbose_name = "领养申请"
        verbose_name_plural = "领养申请"
        ordering = ["-id"]

    def __str__(self):
        return f"{self.animal.name} - {self.user.username}"


class OperationLog(models.Model):
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, verbose_name="操作人")
    action = models.CharField("操作类型", max_length=20)
    model_name = models.CharField("数据模块", max_length=40)
    object_desc = models.CharField("操作对象", max_length=120)
    detail = models.TextField("操作详情", blank=True, default="")
    ip = models.CharField("IP 地址", max_length=40, blank=True, default="")
    created_at = models.DateTimeField("操作时间", auto_now_add=True)

    class Meta:
        verbose_name = "操作日志"
        verbose_name_plural = "操作日志"
        ordering = ["-id"]

    def __str__(self):
        return f"{self.user} {self.action} {self.object_desc}"
