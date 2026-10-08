from rest_framework.pagination import PageNumberPagination


class StandardPagination(PageNumberPagination):
    """Page-number pagination: 12 items per page, client may request up to 100."""

    page_size = 12
    page_size_query_param = "page_size"
    max_page_size = 100
