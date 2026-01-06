"""아카이브 모듈.

오래된 파일들을 월별/카테고리별로 아카이브 폴더로 이동합니다.
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .config import ARCHIVE_DAYS, SYSTEM_FOLDERS, get_category_for_extension
from .utils import (
    format_size,
    get_file_age_days,
    get_month_folder_name,
    safe_move,
    should_skip,
)


@dataclass
class ArchiveResult:
    """아카이브 작업 결과.

    Attributes:
        total_files: 총 파일 수.
        archived_files: 아카이브된 파일 수.
        skipped_files: 건너뛴 파일 수.
        failed_files: 실패한 파일 수.
        total_size: 총 파일 크기 (바이트).
        month_counts: 월별 파일 수.
        category_counts: 카테고리별 파일 수.
        archived_details: 아카이브 상세 정보.
    """

    total_files: int = 0
    archived_files: int = 0
    skipped_files: int = 0
    failed_files: int = 0
    total_size: int = 0
    month_counts: Dict[str, int] = field(default_factory=dict)
    category_counts: Dict[str, int] = field(default_factory=dict)
    archived_details: List[Tuple[str, str, int, Optional[str], Optional[str]]] = field(
        default_factory=list
    )


def get_archivable_files(
    downloads_path: Path,
    days: int = ARCHIVE_DAYS
) -> List[Path]:
    """아카이브 대상 파일 목록을 반환합니다.

    Args:
        downloads_path: 다운로드 폴더 경로.
        days: 아카이브 기준 일수.

    Returns:
        지정 일수 이상 된 파일 목록.
    """
    archivable = []

    # 루트 폴더의 파일
    for item in downloads_path.iterdir():
        if item.is_file() and not should_skip(item):
            if get_file_age_days(item) >= days:
                archivable.append(item)

    # 카테고리 폴더 내 파일들도 검사
    for folder in downloads_path.iterdir():
        if folder.is_dir() and folder.name in SYSTEM_FOLDERS and folder.name != "Archive":
            for item in folder.iterdir():
                if item.is_file() and not should_skip(item):
                    if get_file_age_days(item) >= days:
                        archivable.append(item)

    return archivable


def archive_files(
    downloads_path: Path,
    days: int = ARCHIVE_DAYS,
    dry_run: bool = False,
    verbose: bool = True
) -> ArchiveResult:
    """오래된 파일들을 Archive 폴더로 이동합니다.

    파일은 Archive/YYYY-MM/Category/ 구조로 정리됩니다.

    Args:
        downloads_path: 다운로드 폴더 경로.
        days: 아카이브 기준 일수 (기본 90일).
        dry_run: True면 실제 이동 없이 시뮬레이션만 수행.
        verbose: 상세 출력 여부.

    Returns:
        아카이브 작업 결과.
    """
    result = ArchiveResult()
    archive_base = downloads_path / "Archive"

    if not downloads_path.exists():
        print(f"[오류] 경로가 존재하지 않습니다: {downloads_path}")
        return result

    if verbose:
        dry_run_label = "(시뮬레이션)" if dry_run else ""
        print(f"\n{'=' * 60}")
        print(f"  파일 아카이브 {dry_run_label}")
        print(f"  대상 폴더: {downloads_path}")
        print(f"  기준: {days}일 이상 된 파일")
        print(f"{'=' * 60}\n")

    # 아카이브 대상 파일 수집
    files = get_archivable_files(downloads_path, days)
    result.total_files = len(files)

    if result.total_files == 0:
        if verbose:
            print("  아카이브할 파일이 없습니다.\n")
        return result

    if verbose:
        print(f"  아카이브 대상 파일: {result.total_files}개\n")
        print(f"  {'파일명':<35} {'월별폴더':<10} {'카테고리':<12} {'경과일':>6}")
        print(f"  {'-' * 65}")

    # 파일별 아카이브 수행
    for file_path in files:
        month_folder = get_month_folder_name(file_path)
        category = get_category_for_extension(file_path.suffix)
        age_days = get_file_age_days(file_path)
        file_size = file_path.stat().st_size
        result.total_size += file_size

        dest_dir = archive_base / month_folder / category

        if verbose:
            name_display = _truncate_name(file_path.name, 35)
            print(f"  {name_display:<35} {month_folder:<10} {category:<12} {age_days:>4}일")

        if not dry_run:
            moved_path = safe_move(file_path, dest_dir)
            if moved_path:
                result.archived_files += 1
                result.archived_details.append((
                    file_path.name,
                    month_folder,
                    age_days,
                    str(file_path),
                    str(moved_path)
                ))
                result.month_counts[month_folder] = (
                    result.month_counts.get(month_folder, 0) + 1
                )
                result.category_counts[category] = (
                    result.category_counts.get(category, 0) + 1
                )
            else:
                result.failed_files += 1
        else:
            result.archived_files += 1
            result.month_counts[month_folder] = (
                result.month_counts.get(month_folder, 0) + 1
            )
            result.category_counts[category] = (
                result.category_counts.get(category, 0) + 1
            )

    # 결과 요약 출력
    if verbose:
        print(f"\n  {'-' * 65}")
        print(f"\n  [결과 요약]")
        print(f"  - 총 파일: {result.total_files}개 ({format_size(result.total_size)})")
        print(f"  - 아카이브 완료: {result.archived_files}개")
        if result.failed_files > 0:
            print(f"  - 아카이브 실패: {result.failed_files}개")

        if result.month_counts:
            print(f"\n  [월별 아카이브]")
            for month, count in sorted(result.month_counts.items(), reverse=True):
                print(f"  - {month}: {count}개")

        if result.category_counts:
            print(f"\n  [카테고리별 분류]")
            for category, count in sorted(result.category_counts.items()):
                print(f"  - {category}: {count}개")

        print()

    # 히스토리 저장
    if not dry_run and result.archived_files > 0:
        _save_archive_history(downloads_path, result)

    return result


def _truncate_name(name: str, max_length: int) -> str:
    """파일명을 지정 길이로 자릅니다.

    Args:
        name: 원본 파일명.
        max_length: 최대 길이.

    Returns:
        자른 파일명 (길면 '...' 추가).
    """
    if len(name) > max_length:
        return name[:max_length - 2] + ".."
    return name


def _save_archive_history(
    downloads_path: Path,
    result: ArchiveResult
) -> None:
    """아카이브 작업 히스토리를 저장합니다.

    Args:
        downloads_path: 다운로드 폴더 경로.
        result: 아카이브 결과.
    """
    from .history import FileMove, history_manager

    file_moves = []
    for detail in result.archived_details:
        dest_path = Path(detail[4])
        file_moves.append(FileMove(
            source=detail[3],
            destination=detail[4],
            category=get_category_for_extension(Path(detail[3]).suffix),
            file_size=dest_path.stat().st_size if dest_path.exists() else 0,
            file_mtime=dest_path.stat().st_mtime if dest_path.exists() else 0,
            operation_type="archive",
            month_folder=detail[1],
            age_days=detail[2]
        ))

    history_manager.save_operation(
        operation_type="archive",
        downloads_path=downloads_path,
        files=file_moves,
        summary={
            "total_files": result.total_files,
            "archived_files": result.archived_files,
            "month_counts": result.month_counts,
            "category_counts": result.category_counts
        }
    )


def preview_archive(
    downloads_path: Path,
    days: int = ARCHIVE_DAYS
) -> Dict[str, Dict[str, List[Path]]]:
    """아카이브 결과를 미리 봅니다.

    Args:
        downloads_path: 다운로드 폴더 경로.
        days: 아카이브 기준 일수.

    Returns:
        월별 > 카테고리별 파일 목록 딕셔너리.
    """
    preview: Dict[str, Dict[str, List[Path]]] = {}
    files = get_archivable_files(downloads_path, days)

    for file_path in files:
        month_folder = get_month_folder_name(file_path)
        category = get_category_for_extension(file_path.suffix)

        if month_folder not in preview:
            preview[month_folder] = {}
        if category not in preview[month_folder]:
            preview[month_folder][category] = []

        preview[month_folder][category].append(file_path)

    return preview
