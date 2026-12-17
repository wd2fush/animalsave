# PawHaven 流浪动物救助站管理系统

基于 **Python + Django + MySQL** 的信息管理系统综合实践项目。主题为流浪动物救助站的动物档案与领养申请管理，采用 Django MTV 结构，所有增删改查均通过「弹窗表单 + Ajax + JSON」完成，前后端分离交互、服务端统一校验与响应。

---

## 目录

- [一、项目简介](#一项目简介)
- [二、功能特性](#二功能特性)
- [三、技术栈](#三技术栈)
- [四、系统架构](#四系统架构)
- [五、数据模型设计](#五数据模型设计)
- [六、角色与权限](#六角色与权限)
- [七、页面与路由](#七页面与路由)
- [八、接口文档](#八接口文档)
- [九、关键实现说明](#九关键实现说明)
- [十、Excel 导入导出](#十excel-导入导出)
- [十一、目录结构](#十一目录结构)
- [十二、快速启动](#十二快速启动)
- [十三、演示账号与数据](#十三演示账号与数据)
- [十四、常见问题](#十四常见问题)

---

## 一、项目简介

救助站日常需要维护在册动物的档案、寄养位置与照片，同时记录志愿者/访客提交的领养申请并跟踪审核状态。PawHaven 围绕这两类核心数据展开，提供：

- 门户式首页（游客可直接浏览，展示救助站介绍与公开动物档案）
- 用户注册 / 登录 / 图片验证码 / 访问控制
- 动物种类、动物档案、领养申请三大业务模块的增删改查
- Excel 批量导入 / 导出、模板下载
- 数据统计与可视化（ECharts 离线图表）
- 操作日志审计、角色权限区分

系统默认提供管理员与普通用户两种角色，权限在后端接口强制校验，页面按钮同步按角色显示。

---

## 二、功能特性

### 1. 门户首页与认证

- **门户式首页**：Hero 主视觉、真实动物照片、流浪动物科普；游客访问门户首页不加载任何领养申请数据（数据看板与最近申请仅登录用户可见），避免领养人隐私泄露。
- **登录**：Django Auth + Session；Pillow 动态生成 4 位图片验证码；登录时区分「验证码不正确」「账号不存在」「密码错误」「未填写用户名」等反馈；支持 `next` 参数，登录后回到原目标页。
- **注册**：`RegisterForm` 校验用户名唯一（3-150 字符）与两次密码一致（至少 6 位）；注册成功自动登录且角色固定为普通用户，不接受前端指定角色。
- **访问控制**：自定义 `LoginRequiredMiddleware` 控制访问：门户首页（`/`、`/dashboard/`）公开可访问，其余页面未登录自动跳转登录页并携带 `next` 参数；登录页/注册页/验证码/静态资源/媒体资源白名单放行；Ajax 与 `/api/` 请求未登录时返回 401 JSON。

### 2. 页面框架与模板工程

- `templates/layout/base.html` 母版 + 子页面继承。
- 顶部导航含「档案管理」下拉菜单，左侧竖向导航栏（深蓝渐变侧边栏，图标 + 当前页高亮，窄屏自动退回顶部横条）。
- CSS/JS/图片按 `static/`、`media/` 规范存放。

### 3. 基础数据管理

- **动物种类**：名称、编码、说明；名称/编码唯一。
- **动物档案**：昵称、档案编号、种类、品种特征、性别（公/母/未知）、健康状态（健康/观察中/治疗中/康复中/需特殊照护/未知）、救助日期（不能晚于今天）、月龄（至少 1）、寄养位置、照片、备注。
- 新增/编辑共用弹窗，删除二次确认，全部 Ajax 提交后局部刷新列表。
- 两个模块均支持 Excel 批量导入（必填列校验、按名称/编码或档案编号去重、标准模板下载）与批量删除，按角色限制范围并提示级联影响。

### 4. 领养申请管理

- 关联动物与登记人，记录领养人姓名、年龄（1-120）、性别、联系电话、申请日期、回访日期、实际接走日期、审核状态（待审核/已通过/已接走/已拒绝）与领养理由。
- 联系电话强制校验为 11 位数字且以 1 开头，前端限制最多输入 11 位。
- 回访日期不能早于申请日期。
- 列表支持按动物昵称/档案编号/登记人/领养人姓名/电话/理由搜索，并按状态筛选。
- 新增时从 Session 自动写入当前用户；普通用户只能查看、编辑、删除自己登记的申请，且状态与实际接走日期不可修改。

### 5. 列表增强

- `common/pagination.py` 自定义分页（含省略号），搜索条件翻页保留。
- 日期字段使用 `type=date` 控件；`AnimalCategoryForm`、`AnimalForm`、`AdoptionApplicationForm` 均为 ModelForm。

### 6. 表单校验与统一响应

- `common/responses.py` 统一 `{status, data, error, errors, message}` 响应结构。
- ModelForm 字段错误在输入框下方实时显示。
- `static/js/app.js` 封装公共请求处理（Ajax、弹窗、局部刷新、错误提示）。

### 7. 数据统计与可视化

- `/api/stats/` 返回 ORM 聚合数据：种类分布、申请状态分布、近 N 个月申请趋势、汇总指标（动物总数、申请总数、待审核数、今日新增）。
- 独立统计页展示柱状图、饼图、折线图；支持 3 / 6 / 12 个月统计周期切换。
- ECharts 已本地化到 `static/vendor/echarts.min.js`，可离线显示。

### 8. 文件上传与媒体资源

- `MEDIA_ROOT/MEDIA_URL` 已配置；动物照片通过 `ImageField` + Ajax FormData 上传，列表直接缩略图预览。

### 9. Excel 批量导入与导出

- openpyxl 解析上传的 `.xlsx/.xlsm`；自动识别表格类型（动物种类 / 动物档案）。
- 按种类名称/编码或档案编号判断重复并跳过，返回新增/跳过/失败统计与失败行说明。
- 动物档案支持按当前搜索条件导出 Excel，两个模块均支持标准模板下载。

### 10. 操作日志与审计

- 新增、编辑、删除、批量删除、Excel 导入等关键操作写入 `OperationLog`，记录操作人、操作类型、数据模块、操作对象、详情与 IP。
- 仅管理员可查看操作日志，页面展示最近 100 条并支持关键词搜索与分页。

---

## 三、技术栈

| 类别 | 技术选型 |
| --- | --- |
| 后端框架 | Python 3.10+（已在 Python 3.13 验证）、Django 5.2 LTS |
| 数据库 | MySQL 5.7 / 8.0+（已在本机 MySQL 8.0.45 验证），可切换 SQLite |
| 数据库驱动 | PyMySQL 1.2.4 |
| Excel 处理 | openpyxl 3.1.5 |
| 图片处理 | Pillow 13.0.0（动态验证码、演示数据占位图） |
| 前端 | Django 模板 + 原生 CSS/JavaScript（Ajax / Fetch） |
| 图表 | ECharts（本地离线文件） |
| 认证 | Django Auth + Session + 图片验证码 |

依赖清单见 `requirements.txt`。

---

## 四、系统架构

```text
浏览器（Django 模板 + static/js Ajax）
        │  HTTP / JSON / FormData
        ▼
config/urls.py → web/urls.py（路由分发）
        │
        ├─ common/middleware.py   登录访问控制（白名单、401 JSON、登录跳转）
        ├─ web/views.py           页面渲染 + Ajax JSON 接口
        │      ├─ web/forms.py    ModelForm 服务端校验
        │      ├─ web/services.py 角色判断、可见范围、操作日志
        │      └─ web/models.py   数据模型（ORM）
        ├─ common/responses.py    统一 JSON 响应结构
        └─ common/pagination.py   自定义分页组件
        ▼
   MySQL / SQLite + media/ 上传文件 + static/ 静态资源
```

请求处理流程：

1. `LoginRequiredMiddleware` 判断路径是否在白名单内、用户是否已登录；未登录的页面请求跳转 `/login/?next=...`，Ajax / API 请求返回 401 JSON。
2. 视图根据请求类型渲染模板或处理 POST 数据。
3. 写操作通过 ModelForm 校验，失败返回 `errors` 字段级错误；成功后写操作日志并返回统一 JSON。
4. 前端 `static/js/app.js` 根据响应更新弹窗提示、关闭表单并局部刷新列表。

---

## 五、数据模型设计

### 1. UserProfile（用户资料）

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| user | OneToOne(User) | 关联 Django 内置用户 |
| role | CharField(choices) | 角色：`admin` 管理员 / `staff` 普通用户，默认 `staff` |
| phone | CharField | 联系电话，选填 |

用户创建后由 `post_save` 信号（`web/signals.py`）自动创建资料记录。

### 2. AnimalCategory（动物种类）

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| name | CharField(40, unique) | 种类名称，如 犬、猫、兔 |
| code | CharField(20, unique) | 种类编码，保存时自动转大写 |
| description | TextField | 种类说明，选填 |
| created_at | DateTimeField | 创建时间 |

### 3. Animal（动物档案）

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| name | CharField(80) | 动物昵称 |
| archive_code | CharField(40, unique) | 档案编号，自动转大写 |
| category | ForeignKey(AnimalCategory) | 所属种类，级联删除 |
| breed | CharField(60) | 品种特征 |
| gender | CharField(choices) | 性别：未知 / 公 / 母 |
| health_status | CharField(choices) | 健康状态：未知 / 健康 / 观察中 / 治疗中 / 康复中 / 需特殊照护 |
| intake_date | DateField(null) | 救助日期，不能晚于今天 |
| age_months | PositiveIntegerField | 月龄，至少为 1 |
| foster_location | CharField(80) | 寄养位置 |
| image | ImageField(upload_to=`animals/%Y/%m/`) | 动物照片，选填 |
| remark | TextField | 备注 |
| created_at / updated_at | DateTimeField | 创建 / 更新时间 |

### 4. AdoptionApplication（领养申请）

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| animal | ForeignKey(Animal) | 申请动物，级联删除 |
| user | ForeignKey(User) | 登记人，新增时自动写入当前登录用户 |
| adopter_name | CharField(40) | 领养人姓名，必填 |
| adopter_age | PositiveIntegerField(null) | 领养人年龄，1-120，选填 |
| adopter_gender | CharField(choices) | 领养人性别：男 / 女 / 其他，选填 |
| adopter_phone | CharField(20) | 联系电话，必填，11 位且以 1 开头 |
| apply_date | DateField | 申请日期，默认今天 |
| follow_up_date | DateField | 回访日期，不能早于申请日期 |
| adopted_date | DateField(null) | 实际接走日期，选填，仅管理员可填 |
| status | CharField(choices) | 状态：待审核 / 已通过 / 已接走 / 已拒绝，默认待审核 |
| reason | CharField(200) | 领养理由，选填 |
| created_at | DateTimeField | 创建时间 |

### 5. OperationLog（操作日志）

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| user | ForeignKey(User, SET_NULL) | 操作人 |
| action | CharField(20) | 操作类型：新增 / 编辑 / 删除 / 批量删除 / 导入 |
| model_name | CharField(40) | 数据模块：动物种类 / 动物档案 / 领养申请 |
| object_desc | CharField(120) | 操作对象描述 |
| detail | TextField | 操作详情，如批量删除的 ID 列表 |
| ip | CharField(40) | 客户端 IP（优先取 `X-Forwarded-For`） |
| created_at | DateTimeField | 操作时间 |

### 实体关系

```text
User 1 ── 1 UserProfile
User 1 ── N AdoptionApplication N ── 1 Animal N ── 1 AnimalCategory
User 1 ── N OperationLog
```

---

## 六、角色与权限

系统区分「管理员」与「普通用户」，权限在后端接口强制校验，页面按钮同步按角色显示：

| 功能 | 管理员 | 普通用户 |
| --- | --- | --- |
| 查看动物种类、动物档案 | 全部 | 全部 |
| 新增 / 编辑 / 删除动物种类、动物档案 | ✅ | ❌ |
| 批量删除 | ✅（三个列表均可用） | ✅（仅领养申请，且只能删自己的） |
| Excel 导入 / 导出 / 模板下载 | ✅ | ❌ |
| 查看领养申请 | 全部 | 仅自己提交的 |
| 新增领养申请 | ✅ | ✅（状态强制“待审核”，接走日期不可填） |
| 编辑 / 删除领养申请 | 全部 | 仅自己的，且状态、接走日期不可修改 |
| 审核状态变更 | ✅ | ❌ |
| 实际接走日期登记 | ✅ | ❌ |
| 操作日志 | ✅ | ❌ |
| 数据统计 | ✅ | ✅（仅聚合数据） |
| 工作台指标 | 全部申请 | 我的申请 |

权限实现要点：

- `web/services.py` 提供 `is_admin`、`can_manage_archive`、`visible_applications`、`can_edit_application`、`restrict_application_form` 等公共判断。
- 管理员专属接口通过 `@admin_required` 装饰器校验，非管理员返回 403 统一 JSON。
- 普通用户提交领养申请时，`status` 与 `adopted_date` 字段在服务端被 `disabled`，无法通过篡改请求修改。

---

## 七、页面与路由

| 页面 | 路径 | 访问权限 | 说明 |
| --- | --- | --- | --- |
| 门户首页 / 工作台 | `/`、`/dashboard/` | 公开 | 游客看到门户介绍与公开动物；登录用户看到工作台指标与最近申请 |
| 登录 | `/login/` | 公开 | 账号密码 + 图片验证码，支持 `next` 回跳 |
| 注册 | `/register/` | 公开 | 注册后自动登录，角色固定普通用户 |
| 验证码 | `/captcha/` | 公开 | Pillow 动态生成 PNG 验证码 |
| 动物种类 | `/species/` | 登录 | 列表、搜索、分页；管理员可增删改、批量删除、导入、下载模板 |
| 动物档案 | `/animals/` | 登录 | 列表、搜索、分页、缩略图预览；管理员可增删改、批量删除、导入、导出、下载模板 |
| 领养申请 | `/adoptions/` | 登录 | 按可见范围展示，支持关键词搜索与状态筛选、批量删除 |
| 数据统计 | `/statistics/` | 登录 | 柱状图、饼图、折线图与今日新增汇总 |
| 操作日志 | `/logs/` | 管理员 | 最近 100 条日志，支持搜索与分页 |
| 健康检查 | `/health/` | 登录 | 返回 `{"status": true, "message": "ok"}` |

---

## 八、接口文档

### 统一响应格式

成功：

```json
{
  "status": true,
  "data": {},
  "error": null,
  "errors": {},
  "message": "操作成功"
}
```

失败（HTTP 400 / 401 / 403）：

```json
{
  "status": false,
  "data": {},
  "error": "请检查表单内容",
  "errors": {"adopter_phone": ["联系电话必须为 11 位数字，且以 1 开头"]},
  "message": "请检查表单内容"
}
```

### 接口列表

| 路径 | 方法 | 权限 | 说明 |
| --- | --- | --- | --- |
| `/`、`/dashboard/` | GET | 公开 | 门户首页 / 工作台 |
| `/health/` | GET | 登录 | 健康检查 |
| `/login/` | GET/POST | 公开 | 登录页与登录校验（含验证码） |
| `/register/` | GET/POST | 公开 | 注册页与注册校验（含验证码，注册后自动登录） |
| `/captcha/` | GET | 公开 | 动态生成图片验证码 |
| `/logout/` | POST | 登录 | 退出登录并跳转登录页 |
| `/species/` | GET | 登录 | 动物种类列表（`keyword`、`page`） |
| `/species/save/`、`/species/save/<id>/` | POST | 管理员 | 动物种类新增 / 编辑 |
| `/species/delete/<id>/` | POST | 管理员 | 删除动物种类 |
| `/species/batch-delete/` | POST | 管理员 | 批量删除动物种类（`ids`） |
| `/species/import/` | POST | 管理员 | Excel 批量导入（自动识别种类/动物表格） |
| `/species/template/` | GET | 管理员 | 下载动物种类导入模板 |
| `/animals/` | GET | 登录 | 动物档案列表（`keyword`、`page`） |
| `/animals/save/`、`/animals/save/<id>/` | POST | 管理员 | 动物档案新增 / 编辑（支持照片） |
| `/animals/delete/<id>/` | POST | 管理员 | 删除动物档案 |
| `/animals/batch-delete/` | POST | 管理员 | 批量删除动物档案（`ids`） |
| `/animals/import/` | POST | 管理员 | Excel 批量导入（自动识别种类/动物表格） |
| `/animals/export/` | GET | 管理员 | 按搜索条件导出 Excel |
| `/animals/template/` | GET | 管理员 | 下载动物档案导入模板 |
| `/adoptions/` | GET | 登录 | 领养申请列表（`keyword`、`status`、`page`） |
| `/adoptions/save/`、`/adoptions/save/<id>/` | POST | 登录（按归属） | 领养申请新增 / 编辑 |
| `/adoptions/delete/<id>/` | POST | 登录（按归属） | 删除领养申请 |
| `/adoptions/batch-delete/` | POST | 登录（按归属） | 批量删除领养申请（`ids`） |
| `/statistics/` | GET | 登录 | 统计页面 |
| `/api/stats/` | GET | 登录 | 统计聚合数据（`months=3/6/12`） |
| `/logs/` | GET | 管理员 | 操作日志列表（`keyword`、`page`） |

`/api/stats/` 返回结构示例：

```json
{
  "status": true,
  "data": {
    "category": [{"name": "犬", "value": 4}],
    "status": [{"name": "待审核", "value": 4}],
    "trend": {"labels": ["2026-07", "2026-08"], "values": [0, 3]},
    "summary": {
      "animal_total": 12,
      "application_total": 18,
      "pending_total": 4,
      "animal_today": 0,
      "application_today": 0
    }
  },
  "error": null,
  "errors": {},
  "message": "操作成功"
}
```

---

## 九、关键实现说明

### 1. 访问控制中间件

`common/middleware.py` 的 `LoginRequiredMiddleware` 使用白名单放行：

- 精确放行：`/`、`/dashboard/`
- 前缀放行：`/login/`、`/register/`、`/captcha/`、`/static/`、`/media/`、`/favicon.ico`、`/admin/login/`

未登录时：`/api/` 或带 `X-Requested-With: XMLHttpRequest` 的请求返回 401 JSON；其余页面 302 跳转 `/login/?next=...`。

### 2. 图片验证码

`/captcha/` 使用 Pillow 生成 124×42 PNG，包含随机干扰线，字符集为 `ABCDEFGHJKLMNPQRSTUVWXYZ23456789`（去除易混淆字符），验证码存入 Session，登录/注册校验成功后清除。响应头设置 `Cache-Control: no-store`。

### 3. 弹窗表单 + Ajax

- 页面通过 `json_script` 将当前页行数据传给前端，点击新增/编辑时直接回填弹窗表单。
- `static/js/app.js` 统一处理提交、按钮 loading、错误字段提示、成功后关闭弹窗并刷新列表。
- 图片上传使用 `FormData`，后端同时读取 `request.POST` 与 `request.FILES`。

### 4. Excel 导入的健壮性

- `find_header_row` 在前 8 行内按别名查找表头（忽略空格与大小写），兼容表头上方存在标题行的表格。
- `detect_sheet_kind` 自动判断表格是种类表还是动物表，两个导入接口均兼容，避免前端传错接口。
- 动物种类不存在时自动创建，编码取 `CAT-` + 名称 MD5 前 6 位；档案编号重复则跳过。
- 性别、健康状态等选项列同时兼容中文显示名与英文编码，空值回退为「未知」。

### 5. 分页组件

`common/pagination.py` 支持总页数较多时显示省略号，并自动保留当前搜索条件等查询参数；列表统一每页 8 条，日志每页 12 条。

### 6. 统计聚合

`/api/stats/` 使用 Django ORM 的 `Count`、`TruncMonth` 聚合，按最近 3 / 6 / 12 个月补齐无数据的月份为 0；`static/js/stats.js` 负责 ECharts 渲染与周期切换。

---

## 十、Excel 导入导出

### 动物档案导入格式

表头必须包含：**动物昵称、档案编号、种类名称**；可选列：品种特征、性别、健康状态、救助日期、月龄、寄养位置、备注。

| 列名 | 是否必填 | 说明 |
| --- | --- | --- |
| 动物昵称 | 必填 | 为空则该行失败 |
| 档案编号 | 必填 | 重复则跳过，自动转大写 |
| 种类名称 | 必填 | 不存在时自动创建种类 |
| 品种特征 | 选填 | |
| 性别 | 选填 | 公 / 母 / 未知，或英文编码 |
| 健康状态 | 选填 | 健康 / 观察中 / 治疗中 / 康复中 / 需特殊照护 / 未知 |
| 救助日期 | 选填 | 支持 `YYYY-MM-DD`、`YYYY/MM/DD` |
| 月龄 | 选填 | 非数字回退为 1 |
| 寄养位置 | 选填 | |
| 备注 | 选填 | |

### 动物种类导入格式

表头必须包含：**种类名称、种类编码**；可选列：种类说明。名称或编码重复均跳过。

### 示例与模板

- 示例数据：`initial_data/动物档案示例表.xlsx`、`initial_data/动物种类示例表.xlsx`
- 动物照片素材：`initial_data/photos/`
- 标准模板可在系统内直接下载：「档案管理 → 下载导入模板」，或访问 `/animals/template/`、`/species/template/`

---

## 十一、目录结构

```text
animalsave/
├── manage.py                 Django 管理入口
├── requirements.txt          依赖清单
├── README.md                 项目说明
├── config/                   项目配置
│   ├── settings.py           数据库、静态/媒体资源、中间件等
│   ├── urls.py               根路由
│   ├── wsgi.py / asgi.py     部署入口
├── common/                   公共组件
│   ├── middleware.py         登录访问控制中间件
│   ├── pagination.py         自定义分页组件
│   └── responses.py          统一 JSON 响应
├── web/                      业务应用
│   ├── models.py             数据模型（UserProfile / AnimalCategory / Animal / AdoptionApplication / OperationLog）
│   ├── forms.py              ModelForm 表单
│   ├── views.py              页面与 JSON 接口
│   ├── urls.py               路由
│   ├── services.py           角色判断与操作日志
│   ├── signals.py            用户资料自动创建信号
│   ├── migrations/           数据库迁移文件
│   └── management/commands/seed_demo.py  初始化演示数据
├── templates/                页面模板
│   ├── layout/base.html      母版
│   ├── accounts/             登录、注册
│   ├── includes/             表单字段、分页片段
│   └── web/                  首页、种类、档案、领养、统计、日志页面
├── static/                   静态资源
│   ├── css/                  系统、登录门户、工作台、侧边栏样式
│   ├── js/app.js             公共 Ajax / 弹窗 / 局部刷新逻辑
│   ├── js/stats.js           图表渲染
│   └── vendor/echarts.min.js 离线 ECharts
├── media/                    上传照片（运行时生成，不入库）
└── initial_data/             Excel 示例数据与照片素材
```

---

## 十二、快速启动

### 1. 运行环境

- Python 3.10+（已在 Python 3.13 验证）
- MySQL 5.7 / 8.0+（已在本机 MySQL 8.0.45 验证）

### 2. 启动步骤

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 创建数据库（登录 MySQL 后执行）
CREATE DATABASE lab_gear DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

# 3. 数据库迁移
python manage.py makemigrations
python manage.py migrate

# 4. 初始化演示数据（可重复执行）
python manage.py seed_demo

# 5. 启动服务
python manage.py runserver 0.0.0.0:8000
```

浏览器访问：<http://127.0.0.1:8000/>

### 3. 数据库配置

默认连接本机 MySQL，可通过环境变量覆盖：

| 环境变量 | 默认值 | 说明 |
| --- | --- | --- |
| `DB_ENGINE` | `mysql` | 设为 `sqlite` 可改用 SQLite 快速体验 |
| `DB_NAME` | `lab_gear` | 数据库名 |
| `DB_USER` | `root` | 用户名 |
| `DB_PASSWORD` | `123456` | 密码 |
| `DB_HOST` | `127.0.0.1` | 主机 |
| `DB_PORT` | `3306` | 端口 |
| `DJANGO_SECRET_KEY` | 内置开发密钥 | 生产环境务必通过环境变量覆盖 |

SQLite 快速体验示例（PowerShell）：

```powershell
$env:DB_ENGINE = "sqlite"
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

---

## 十三、演示账号与数据

执行 `python manage.py seed_demo` 后自动创建：

| 账号 | 密码 | 角色 | 说明 |
| --- | --- | --- | --- |
| `admin` | `admin123456` | 管理员 | 可见操作日志、Excel 导入入口 |
| `staff` | `staff123456` | 普通用户 | 仅可操作自己登记的领养申请 |

演示数据包括：

- 4 个动物种类：犬、猫、兔、其他
- 12 份动物档案（附自动生成的占位照片）
- 18 条领养申请（覆盖待审核、已通过、已接走、已拒绝各状态）
- 1 条初始化操作日志

命令可重复执行，已存在的数据会自动跳过或重置密码。

---

## 十四、常见问题

**Q：启动时报数据库连接失败？**
检查 MySQL 服务是否启动，确认 `DB_NAME` 已创建，并核对 `DB_USER` / `DB_PASSWORD` / `DB_HOST` / `DB_PORT` 环境变量或默认值。

**Q：没有 MySQL 环境怎么演示？**
设置环境变量 `DB_ENGINE=sqlite` 后重新执行 `migrate` 与 `seed_demo`，数据库文件为项目根目录下的 `db.sqlite3`。

**Q：上传的照片不显示？**
确认 `MEDIA_ROOT` 目录存在且可写；开发模式下由 `config/urls.py` 中的 `static(settings.MEDIA_URL, ...)` 提供访问。

**Q：图表不显示？**
ECharts 已本地化到 `static/vendor/echarts.min.js`，确认静态文件服务正常且 `/api/stats/` 返回成功（未登录会返回 401）。

**Q：Excel 导入提示找不到表头？**
确认表格前 8 行内存在包含必填列名的表头行；可下载系统提供的标准模板对照列名。列名支持常见别名并忽略空格与大小写。

**Q：如何部署到生产环境？**
将 `DEBUG` 改为 `False`、配置 `ALLOWED_HOSTS` 与 `DJANGO_SECRET_KEY`、执行 `python manage.py collectstatic`，使用 WSGI 服务器（如 gunicorn / uWSGI）托管，并由 Nginx 提供静态与媒体文件服务。
