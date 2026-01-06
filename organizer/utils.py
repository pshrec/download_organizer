"""유틸리티 함수 모듈.

파일 필터링, 날짜 처리, 파일 이동 등 공통 유틸리티 함수를 제공합니다.
"""

import shutil
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from .config import EXCLUDED_PATTERNS, SYSTEM_FOLDERS


def is_hidden_file(path: Path) -> bool:
    """숨김 파일인지 확인합니다.

    Args:
        path: 확인할 파일 경로.

    Returns:
        숨김 파일이면 True.
    """
    return path.name.startswith(".")


def is_excluded_file(path: Path) -> bool:
    """제외 대상 파일인지 확인합니다.

    Args:
        path: 확인할 파일 경로.

    Returns:
        제외 패턴에 해당하면 True.
    """
    return path.name in EXCLUDED_PATTERNS


def is_system_folder(path: Path) -> bool:
    """시스템/카테고리 폴더인지 확인합니다.

    Args:
        path: 확인할 경로.

    Returns:
        시스템 폴더면 True.
    """
    return path.name in SYSTEM_FOLDERS


def should_skip(path: Path) -> bool:
    """처리에서 건너뛸 파일/폴더인지 확인합니다.

    Args:
        path: 확인할 경로.

    Returns:
        건너뛰어야 하면 True.
    """
    if is_hidden_file(path):
        return True
    if is_excluded_file(path):
        return True
    if path.is_dir() and is_system_folder(path):
        return True
    return False


def get_file_modified_date(path: Path) -> datetime:
    """파일의 수정 날짜를 반환합니다.

    Args:
        path: 파일 경로.

    Returns:
        파일 수정 날짜/시간.
    """
    return datetime.fromtimestamp(path.stat().st_mtime)


def get_file_age_days(path: Path) -> int:
    """파일이 수정된 후 경과한 일수를 반환합니다.

    Args:
        path: 파일 경로.

    Returns:
        경과 일수.
    """
    modified = get_file_modified_date(path)
    return (datetime.now() - modified).days


def get_month_folder_name(path: Path) -> str:
    """파일의 수정 날짜를 기반으로 월별 폴더명을 생성합니다.

    Args:
        path: 파일 경로.

    Returns:
        'YYYY-MM' 형식의 폴더명.
    """
    modified = get_file_modified_date(path)
    return modified.strftime("%Y-%m")


def safe_move(
    src: Path,
    dest_dir: Path,
    preserve_metadata: bool = True
) -> Optional[Path]:
    """파일을 안전하게 이동합니다.

    동일한 이름의 파일이 있으면 번호를 붙여 충돌을 방지합니다.

    Args:
        src: 원본 파일 경로.
        dest_dir: 대상 디렉토리.
        preserve_metadata: 메타데이터 보존 여부 (현재 항상 True로 동작).

    Returns:
        이동된 파일의 경로. 실패 시 None.
    """
    if not src.exists():
        return None

    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / src.name

    # 파일명 충돌 시 번호 추가
    if dest.exists():
        base = src.stem
        ext = src.suffix
        counter = 1
        while dest.exists():
            dest = dest_dir / f"{base}_{counter}{ext}"
            counter += 1

    try:
        shutil.move(str(src), str(dest))
        return dest
    except Exception as e:
        print(f"  [오류] 파일 이동 실패: {src.name} - {e}")
        return None


def format_size(size_bytes: int) -> str:
    """바이트 크기를 읽기 쉬운 형식으로 변환합니다.

    Args:
        size_bytes: 바이트 단위 크기.

    Returns:
        'X.X KB', 'X.X MB' 등의 형식 문자열.
    """
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if size_bytes < 1024.0:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.1f} PB"


def get_files_in_directory(
    directory: Path,
    recursive: bool = False
) -> List[Path]:
    """디렉토리 내 파일 목록을 반환합니다.

    Args:
        directory: 대상 디렉토리.
        recursive: 하위 디렉토리 포함 여부.

    Returns:
        파일 경로 리스트.
    """
    files = []
    if recursive:
        for item in directory.rglob("*"):
            if item.is_file() and not should_skip(item):
                files.append(item)
    else:
        for item in directory.iterdir():
            if item.is_file() and not should_skip(item):
                files.append(item)
    return files
