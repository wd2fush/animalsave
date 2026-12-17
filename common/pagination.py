"""自定义分页组件：支持省略号与查询参数保留。"""
from urllib.parse import urlencode


class Pagination:
    def __init__(self, current_page, total_count, base_url, params=None, per_page=10, max_links=7):
        try:
            current_page = int(current_page)
        except (TypeError, ValueError):
            current_page = 1
        self.total_count = total_count
        self.per_page = per_page
        self.base_url = base_url
        self.params = {k: v for k, v in (params or {}).items() if v not in (None, "")}
        self.total_pages = max(1, (total_count + per_page - 1) // per_page)
        self.current = max(1, min(current_page, self.total_pages))
        self.start = (self.current - 1) * per_page
        self.end = self.start + per_page
        self.items = self._build_items(max_links)

    def _url(self, page):
        query = dict(self.params)
        query["page"] = page
        return f"{self.base_url}?{urlencode(query)}"

    def _build_items(self, max_links):
        total = self.total_pages
        if total <= max_links:
            numbers = list(range(1, total + 1))
        else:
            side = max(1, (max_links - 3) // 2)
            if self.current <= side + 2:
                numbers = list(range(1, max_links - 1)) + ["...", total]
            elif self.current >= total - side - 1:
                numbers = [1, "..."] + list(range(total - max_links + 3, total + 1))
            else:
                numbers = (
                    [1, "..."]
                    + list(range(self.current - 1, self.current + 2))
                    + ["...", total]
                )
        return [
            {
                "num": number,
                "url": self._url(number),
                "active": number == self.current,
                "ellipsis": number == "...",
            }
            for number in numbers
        ]

    @property
    def has_previous(self):
        return self.current > 1

    @property
    def has_next(self):
        return self.current < self.total_pages

    @property
    def previous_url(self):
        return self._url(self.current - 1)

    @property
    def next_url(self):
        return self._url(self.current + 1)
