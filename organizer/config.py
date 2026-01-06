"""설정 및 카테고리 정의 모듈.

이 모듈은 다운로드 정리 도구의 설정값과 파일 카테고리 매핑을 정의합니다.
"""

from typing import List

# 파일 확장자별 카테고리 매핑
CATEGORY_EXTENSIONS = {
    "Images": {
        ".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg", ".webp",
        ".ico", ".tiff", ".tif", ".heic", ".heif", ".raw", ".psd"
    },
    "Documents": {
        ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx",
        ".txt", ".rtf", ".odt", ".ods", ".odp", ".csv", ".hwp", ".hwpx",
        ".md", ".json", ".xml", ".yaml", ".yml"
    },
    "Videos": {
        ".mp4", ".avi", ".mkv", ".mov", ".wmv", ".flv", ".webm",
        ".m4v", ".mpeg", ".mpg", ".3gp", ".ts"
    },
    "Audio": {
        ".mp3", ".wav", ".flac", ".aac", ".ogg", ".wma", ".m4a",
        ".aiff", ".opus", ".mid", ".midi"
    },
    "Archives": {
        ".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz",
        ".tar.gz", ".tar.bz2", ".tar.xz", ".tgz", ".dmg", ".iso"
    },
    "Programs": {
        ".exe", ".msi", ".app", ".deb", ".rpm", ".pkg", ".apk", ".ipa"
    },
    "Code": {
        ".py", ".js", ".ts", ".java", ".c", ".cpp", ".h", ".hpp",
        ".cs", ".go", ".rs", ".rb", ".php", ".swift", ".kt", ".scala",
        ".html", ".css", ".scss", ".sass", ".less", ".sql", ".sh", ".bash"
    },
}

# 기본 카테고리 (매칭되지 않는 파일)
DEFAULT_CATEGORY = "Others"

# 아카이브 기준 일수
ARCHIVE_DAYS = 90

# 제외할 파일/폴더 패턴
EXCLUDED_PATTERNS = {
    ".DS_Store",
    ".localized",
    "Thumbs.db",
    "desktop.ini",
}

# 제외할 폴더명 (카테고리 폴더 및 아카이브 폴더)
SYSTEM_FOLDERS = {
    "Images", "Documents", "Videos", "Audio", "Archives",
    "Programs", "Code", "Others", "Archive"
}


def get_category_for_extension(extension: str) -> str:
    """확장자에 해당하는 카테고리를 반환합니다.

    Args:
        extension: 파일 확장자 (예: '.pdf', '.jpg')

    Returns:
        해당 확장자의 카테고리명. 매칭되지 않으면 DEFAULT_CATEGORY 반환.
    """
    ext_lower = extension.lower()
    for category, extensions in CATEGORY_EXTENSIONS.items():
        if ext_lower in extensions:
            return category
    return DEFAULT_CATEGORY


def get_all_categories() -> List[str]:
    """모든 카테고리 목록을 반환합니다.

    Returns:
        카테고리명 리스트 (기본 카테고리 포함).
    """
    return list(CATEGORY_EXTENSIONS.keys()) + [DEFAULT_CATEGORY]
