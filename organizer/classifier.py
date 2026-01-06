"""파일 분류 모듈.

다운로드 폴더의 파일들을 확장자별 카테고리로 분류합니다.
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .config import get_category_for_extension
from .utils import format_size, get_files_in_directory, safe_move


@dataclass
class ClassifyResult:
    """분류 작업 결과.

    Attributes:
        total_files: 총 파일 수.
        moved_files: 이동된 파일 수.
        skipped_files: 건너뛴 파일 수.
        failed_files: 실패한 파일 수.
        total_size: 총 파일 크기 (바이트).
        category_counts: 카테고리별 파일 수.
        moved_details: 이동 상세 정보 (파일명, 원본경로, 카테고리, 대상경로).
    """

    total_files: int = 0
    moved_files: int = 0
    skipped_files: int = 0
    failed_files: int = 0
    total_size: int = 0
    category_counts: Dict[str, int] = field(default_factory=dict)
    moved_details: List[Tuple[str, str, str, Optional[str]]] = field(
        default_factory=list
    )


def classify_files(
    downloads_path: Path,
    dry_run: bool = False,
    verbose: bool = True
) -> ClassifyResult:
    """다운로드 폴더의 파일들을 확장자별로 분류합니다.

    Args:
        downloads_path: 다운로드 폴더 경로.
        dry_run: True면 실제 이동 없이 시뮬레이션만 수행.
        verbose: 상세 출력 여부.

    Returns:
        분류 작업 결과.
    """
    result = ClassifyResult()

    if not downloads_path.exists():
        print(f"[오류] 경로가 존재하지 않습니다: {downloads_path}")
        return result

    if verbose:
        dry_run_label = "(시뮬레이션)" if dry_run else ""
        print(f"\n{'=' * 60}")
        print(f"  파일 분류 {dry_run_label}")
        print(f"  대상 폴더: {downloads_path}")
        print(f"{'=' * 60}\n")

    # 분류 대상 파일 수집
    files = get_files_in_directory(downloads_path, recursive=False)
    result.total_files = len(files)

    if result.total_files == 0:
        if verbose:
            print("  분류할 파일이 없습니다.\n")
        return result

    if verbose:
        print(f"  분류 대상 파일: {result.total_files}개\n")
        print(f"  {'파일명':<40} {'카테고리':<12} {'크기':>10}")
        print(f"  {'-' * 62}")

    # 파일별 분류 수행
    for file_path in files:
        category = get_category_for_extension(file_path.suffix)
        file_size = file_path.stat().st_size
        result.total_size += file_size

        dest_dir = downloads_path / category

        if verbose:
            size_str = format_size(file_size)
            print(f"  {file_path.name:<40} {category:<12} {size_str:>10}")

        if not dry_run:
            moved_path = safe_move(file_path, dest_dir)
            if moved_path:
                result.moved_files += 1
                result.moved_details.append(
                    (file_path.name, str(file_path), category, str(moved_path))
                )
                result.category_counts[category] = (
                    result.category_counts.get(category, 0) + 1
                )
            else:
                result.failed_files += 1
        else:
            result.moved_files += 1
            result.moved_details.append(
                (file_path.name, str(file_path), category, None)
            )
            result.category_counts[category] = (
                result.category_counts.get(category, 0) + 1
            )

    # 결과 요약 출력
    if verbose:
        print(f"\n  {'-' * 62}")
        print(f"\n  [결과 요약]")
        print(f"  - 총 파일: {result.total_files}개 ({format_size(result.total_size)})")
        print(f"  - 이동 완료: {result.moved_files}개")
        if result.failed_files > 0:
            print(f"  - 이동 실패: {result.failed_files}개")

        if result.category_counts:
            print(f"\n  [카테고리별 분류]")
            for category, count in sorted(result.category_counts.items()):
                print(f"  - {category}: {count}개")

        print()

    # 히스토리 저장
    if not dry_run and result.moved_files > 0:
        _save_classify_history(downloads_path, result, dry_run)

    return result


def _save_classify_history(
    downloads_path: Path,
    result: ClassifyResult,
    dry_run: bool
) -> None:
    """분류 작업 히스토리를 저장합니다.

    Args:
        downloads_path: 다운로드 폴더 경로.
        result: 분류 결과.
        dry_run: 시뮬레이션 모드 여부.
    """
    try:
        from .history import FileMove, history_manager

        file_moves = []
        for filename, source, category, destination in result.moved_details:
            if destination:
                file_path = Path(destination)
                file_moves.append(FileMove(
                    source=source,
                    destination=destination,
                    category=category,
                    file_size=file_path.stat().st_size if file_path.exists() else 0,
                    file_mtime=file_path.stat().st_mtime if file_path.exists() else 0,
                    operation_type="classify"
                ))

        summary = {
            "total_files": result.total_files,
            "success_count": result.moved_files,
            "failed_count": result.failed_files,
            "total_size": result.total_size
        }

        history_manager.save_operation(
            operation_type="organize",
            downloads_path=downloads_path,
            files=file_moves,
            dry_run=dry_run,
            summary=summary
        )
    except Exception as e:
        print(f"  [경고] 작업 기록 저장 실패: {e}")


def preview_classification(downloads_path: Path) -> Dict[str, List[Path]]:
    """분류 결과를 미리 봅니다.

    실제 이동 없이 어떤 파일이 어디로 갈지 확인합니다.

    Args:
        downloads_path: 다운로드 폴더 경로.

    Returns:
        카테고리별 파일 목록 딕셔너리.
    """
    preview: Dict[str, List[Path]] = {}

    files = get_files_in_directory(downloads_path, recursive=False)

    for file_path in files:
        category = get_category_for_extension(file_path.suffix)
        if category not in preview:
            preview[category] = []
        preview[category].append(file_path)

    return preview
