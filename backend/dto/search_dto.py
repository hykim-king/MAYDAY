from dataclasses import dataclass

@dataclass
class SearchDTO:

    page_no : int = 1   # 페이지 번호
    page_size : int = 10   # 페이지 크기
    search_div : str = ""   # 검색 구분
    search_word : str = ""   # 검색어