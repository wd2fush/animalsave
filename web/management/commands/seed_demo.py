"""初始化演示数据：python manage.py seed_demo（可重复执行）。"""
from datetime import date, timedelta
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from PIL import Image, ImageDraw, ImageFont

from web.models import AdoptionApplication, Animal, AnimalCategory, OperationLog, UserProfile


class Command(BaseCommand):
    help = "创建演示账号、动物种类、动物档案与领养申请"

    def handle(self, *args, **options):
        admin, _ = User.objects.get_or_create(
            username="admin",
            defaults={"is_staff": True, "is_superuser": True},
        )
        admin.set_password("admin123456")
        admin.save()
        admin_profile, _ = UserProfile.objects.get_or_create(user=admin)
        admin_profile.role = "admin"
        admin_profile.phone = "13800000001"
        admin_profile.save()

        staff, _ = User.objects.get_or_create(username="staff")
        staff.set_password("staff123456")
        staff.save()
        staff_profile, _ = UserProfile.objects.get_or_create(user=staff)
        staff_profile.role = "staff"
        staff_profile.phone = "13800000002"
        staff_profile.save()

        category_specs = [
            ("犬", "CAT-DOG", "犬类动物，需较大活动空间"),
            ("猫", "CAT-CAT", "猫科动物，性格独立"),
            ("兔", "CAT-RABBIT", "小型草食动物"),
            ("其他", "CAT-OTHER", "其他救助动物"),
        ]
        categories = {}
        for name, code, description in category_specs:
            category, _ = AnimalCategory.objects.get_or_create(
                name=name, defaults={"code": code, "description": description}
            )
            categories[name] = category

        animal_specs = [
            ("豆豆", "PAW-2026-001", "犬", "中华田园犬", 8, "A 区 03 号"),
            ("橘子", "PAW-2026-002", "猫", "橘猫", 5, "B 区 01 号"),
            ("奶糖", "PAW-2026-003", "猫", "布偶串串", 3, "B 区 02 号"),
            ("小黑", "PAW-2026-004", "犬", "拉布拉多串串", 14, "A 区 05 号"),
            ("团子", "PAW-2026-005", "兔", "垂耳兔", 6, "C 区 01 号"),
            ("阿黄", "PAW-2026-006", "犬", "中华田园犬", 24, "A 区 01 号"),
            ("雪球", "PAW-2026-007", "猫", "白猫", 10, "B 区 04 号"),
            ("花生", "PAW-2026-008", "兔", "侏儒兔", 4, "C 区 03 号"),
            ("旺财", "PAW-2026-009", "犬", "柯基串串", 18, "A 区 07 号"),
            ("芝麻", "PAW-2026-010", "猫", "狸花猫", 7, "B 区 06 号"),
            ("年糕", "PAW-2026-011", "兔", "熊猫兔", 9, "C 区 05 号"),
            ("点点", "PAW-2026-012", "其他", "豚鼠", 2, "D 区 01 号"),
        ]

        image_dir = Path(settings.MEDIA_ROOT) / "animals" / "demo"
        image_dir.mkdir(parents=True, exist_ok=True)
        colors = [(227, 154, 43), (47, 111, 219), (49, 158, 116), (139, 111, 214)]

        for index, (name, code, category_name, breed, age, location) in enumerate(animal_specs):
            image_path = image_dir / f"{code.lower()}.png"
            if not image_path.exists():
                image = Image.new("RGB", (280, 180), colors[index % len(colors)])
                draw = ImageDraw.Draw(image)
                draw.rounded_rectangle((12, 12, 268, 168), radius=14, outline=(255, 255, 255), width=2)
                try:
                    font = ImageFont.load_default(size=20)
                except TypeError:
                    font = ImageFont.load_default()
                draw.text((24, 78), code, font=font, fill=(255, 255, 255))
                image.save(image_path)

            Animal.objects.get_or_create(
                archive_code=code,
                defaults={
                    "name": name,
                    "category": categories[category_name],
                    "breed": breed,
                    "intake_date": date(2025, 10, 1) + timedelta(days=index * 8),
                    "age_months": age,
                    "foster_location": location,
                    "image": f"animals/demo/{image_path.name}",
                    "remark": "救助站示例档案",
                },
            )

        animals = list(Animal.objects.order_by("id"))
        reasons = ["有固定住所，愿意定期回访", "家里有同类宠物陪伴", "参与社区救助志愿项目", "办公室同事共同照顾", "退休后希望有陪伴"]
        statuses = ["adopted", "approved", "pending", "adopted", "rejected"]
        today = date.today()
        for index in range(18):
            animal = animals[index % len(animals)]
            user = staff if index % 3 else admin
            apply_date = today - timedelta(days=(index * 9) % 165)
            follow_up_date = apply_date + timedelta(days=7)
            status = statuses[index % len(statuses)]
            adopted_date = follow_up_date - timedelta(days=1) if status == "adopted" else None
            AdoptionApplication.objects.get_or_create(
                animal=animal,
                user=user,
                apply_date=apply_date,
                follow_up_date=follow_up_date,
                reason=reasons[index % len(reasons)],
                defaults={"status": status, "adopted_date": adopted_date},
            )

        if not OperationLog.objects.exists():
            OperationLog.objects.create(
                user=admin,
                action="导入",
                model_name="动物档案",
                object_desc="初始化救助站演示数据",
                detail="创建 4 个种类、12 份动物档案、18 条领养申请",
                ip="127.0.0.1",
            )

        self.stdout.write(
            self.style.SUCCESS("初始化完成：管理员 admin/admin123456，普通用户 staff/staff123456")
        )
