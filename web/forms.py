"""ModelForm 表单定义。"""
import re
from datetime import date

from django import forms
from django.contrib.auth.models import User

from .models import AdoptionApplication, Animal, AnimalCategory


class RegisterForm(forms.Form):
    """注册表单：用户名唯一、两次密码一致。角色固定为普通用户，不接受前端指定。"""

    username = forms.CharField(
        max_length=150,
        min_length=3,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "3-150 个字符", "autocomplete": "username"}),
        label="用户名",
    )
    password = forms.CharField(
        min_length=6,
        widget=forms.PasswordInput(attrs={"class": "form-control", "placeholder": "至少 6 位", "autocomplete": "new-password"}),
        label="密码",
    )
    password2 = forms.CharField(
        widget=forms.PasswordInput(attrs={"class": "form-control", "placeholder": "请再次输入密码", "autocomplete": "new-password"}),
        label="确认密码",
    )
    phone = forms.CharField(
        required=False,
        max_length=20,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "选填"}),
        label="联系电话",
    )

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if User.objects.filter(username=username).exists():
            raise forms.ValidationError("该用户名已被注册")
        return username

    def clean(self):
        cleaned = super().clean()
        password = cleaned.get("password")
        password2 = cleaned.get("password2")
        if password and password2 and password != password2:
            self.add_error("password2", "两次输入的密码不一致")
        return cleaned


class AnimalCategoryForm(forms.ModelForm):
    class Meta:
        model = AnimalCategory
        fields = ["name", "code", "description"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "如 犬、猫、兔"}),
            "code": forms.TextInput(attrs={"class": "form-control", "placeholder": "如 CAT-DOG"}),
            "description": forms.Textarea(
                attrs={"class": "form-control", "rows": 3, "placeholder": "选填"}
            ),
        }
        labels = {"name": "种类名称", "code": "种类编码", "description": "种类说明"}

    def clean_name(self):
        return self.cleaned_data["name"].strip()

    def clean_code(self):
        return self.cleaned_data["code"].strip().upper()


class AnimalForm(forms.ModelForm):
    class Meta:
        model = Animal
        fields = [
            "name",
            "archive_code",
            "category",
            "breed",
            "gender",
            "health_status",
            "intake_date",
            "age_months",
            "foster_location",
            "image",
            "remark",
        ]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "请输入动物昵称"}),
            "archive_code": forms.TextInput(attrs={"class": "form-control", "placeholder": "如 PAW-2026-001"}),
            "category": forms.Select(attrs={"class": "form-control"}),
            "breed": forms.TextInput(attrs={"class": "form-control", "placeholder": "如 中华田园犬"}),
            "gender": forms.Select(attrs={"class": "form-control"}),
            "health_status": forms.Select(attrs={"class": "form-control"}),
            "intake_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "age_months": forms.NumberInput(attrs={"class": "form-control", "min": 1}),
            "foster_location": forms.TextInput(attrs={"class": "form-control", "placeholder": "如 A 区 03 号寄养位"}),
            "image": forms.FileInput(attrs={"class": "form-control", "accept": "image/*"}),
            "remark": forms.Textarea(attrs={"class": "form-control", "rows": 2, "placeholder": "选填"}),
        }
        labels = {
            "name": "动物昵称",
            "archive_code": "档案编号",
            "category": "动物种类",
            "breed": "品种特征",
            "gender": "性别",
            "health_status": "健康状态",
            "intake_date": "救助日期",
            "age_months": "月龄",
            "foster_location": "寄养位置",
            "image": "动物照片",
            "remark": "备注",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # 日期选择框最多只能选到今天
        self.fields["intake_date"].widget.attrs["max"] = date.today().isoformat()

    def clean_archive_code(self):
        return self.cleaned_data["archive_code"].strip().upper()

    def clean_intake_date(self):
        taken = self.cleaned_data.get("intake_date")
        if taken and taken > date.today():
            raise forms.ValidationError("救助日期不能晚于今天")
        return taken

    def clean_age_months(self):
        age = self.cleaned_data["age_months"]
        if age < 1:
            raise forms.ValidationError("月龄至少为 1")
        return age


class AdoptionApplicationForm(forms.ModelForm):
    class Meta:
        model = AdoptionApplication
        fields = [
            "animal", "adopter_name", "adopter_age", "adopter_gender", "adopter_phone",
            "apply_date", "follow_up_date", "adopted_date", "status", "reason",
        ]
        widgets = {
            "animal": forms.Select(attrs={"class": "form-control"}),
            "adopter_name": forms.TextInput(attrs={"class": "form-control", "placeholder": "请输入领养人姓名"}),
            "adopter_age": forms.NumberInput(attrs={"class": "form-control", "min": 1, "max": 120, "placeholder": "选填"}),
            "adopter_gender": forms.Select(attrs={"class": "form-control"}),
            "adopter_phone": forms.TextInput(attrs={"class": "form-control", "placeholder": "请输入 11 位手机号", "maxlength": 11, "inputmode": "numeric"}),
            "apply_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "follow_up_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "adopted_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "status": forms.Select(attrs={"class": "form-control"}),
            "reason": forms.TextInput(attrs={"class": "form-control", "placeholder": "如 有固定住所，愿意定期回访"}),
        }
        labels = {
            "animal": "申请动物",
            "adopter_name": "领养人姓名",
            "adopter_age": "领养人年龄",
            "adopter_gender": "领养人性别",
            "adopter_phone": "联系电话",
            "apply_date": "申请日期",
            "follow_up_date": "回访日期",
            "adopted_date": "实际接走日期",
            "status": "状态",
            "reason": "领养理由",
        }

    def clean_adopter_age(self):
        age = self.cleaned_data.get("adopter_age")
        if age is not None and not 1 <= age <= 120:
            raise forms.ValidationError("年龄应在 1 - 120 岁之间")
        return age

    def clean_adopter_phone(self):
        phone = (self.cleaned_data.get("adopter_phone") or "").strip()
        if not re.fullmatch(r"1\d{10}", phone):
            raise forms.ValidationError("联系电话必须为 11 位数字，且以 1 开头")
        return phone

    def clean(self):
        cleaned_data = super().clean()
        apply_date = cleaned_data.get("apply_date")
        follow_up_date = cleaned_data.get("follow_up_date")
        if apply_date and follow_up_date and follow_up_date < apply_date:
            self.add_error("follow_up_date", "回访日期不能早于申请日期")
        return cleaned_data
