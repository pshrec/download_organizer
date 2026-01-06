#!/usr/bin/env python3
"""Download Organizer - 다운로드 폴더 정리 CLI 도구.

사용법:
    python main.py organize              # 파일 분류
    python main.py archive               # 오래된 파일 아카이브
    python main.py all                   # 분류 + 아카이브 동시 수행
    python main.py status                # 현재 상태 확인
    python main.py history               # 작업 기록 조회
    python main.py undo                  # 마지막 작업 복구
"""

import argparse
import sys
from pathlib import Path

from organizer.archiver import archive_files, get_archivable_files
from organizer.classifier import classify_files
from organizer.config import ARCHIVE_DAYS, get_all_categories
from organizer.history import history_manager
from organizer.utils import format_size, get_files_in_directory

# 기본 다운로드 폴더 경로
DEFAULT_DOWNLOADS_PATH = Path.home() / "Downloads"


def print_header() -> None:
    """프로그램 헤더를 출력합니다."""
    print()
    print("  ╔════════════════════════════════════════════════════════╗")
    print("  ║         Download Organizer v1.0                        ║")
    print("  ║         다운로드 폴더 자동 정리 도구                      ║")
    print("  ╚════════════════════════════════════════════════════════╝")


def cmd_organize(args: argparse.Namespace) -> int:
    """파일 분류 명령을 처리합니다.

    Args:
        args: 명령줄 인자.

    Returns:
        종료 코드.
    """
    downloads_path = Path(args.path)

    if args.dry_run:
        print("\n  [시뮬레이션 모드] 실제 파일 이동 없이 결과를 미리 봅니다.\n")

    result = classify_files(
        downloads_path,
        dry_run=args.dry_run,
        verbose=not args.quiet
    )

    if result.moved_files > 0:
        print("  파일 분류가 완료되었습니다!")
    return 0


def cmd_archive(args: argparse.Namespace) -> int:
    """아카이브 명령을 처리합니다.

    Args:
        args: 명령줄 인자.

    Returns:
        종료 코드.
    """
    downloads_path = Path(args.path)
    days = args.days

    if args.dry_run:
        print("\n  [시뮬레이션 모드] 실제 파일 이동 없이 결과를 미리 봅니다.\n")

    result = archive_files(
        downloads_path,
        days=days,
        dry_run=args.dry_run,
        verbose=not args.quiet
    )

    if result.archived_files > 0:
        print("  아카이브가 완료되었습니다!")
    return 0


def cmd_all(args: argparse.Namespace) -> int:
    """분류와 아카이브를 동시에 수행합니다.

    Args:
        args: 명령줄 인자.

    Returns:
        종료 코드.
    """
    downloads_path = Path(args.path)
    days = args.days

    if args.dry_run:
        print("\n  [시뮬레이션 모드] 실제 파일 이동 없이 결과를 미리 봅니다.\n")

    # 1단계: 파일 분류
    print("\n  [1/2] 파일 분류 중...")
    classify_result = classify_files(
        downloads_path,
        dry_run=args.dry_run,
        verbose=not args.quiet
    )

    # 2단계: 아카이브
    print("\n  [2/2] 아카이브 중...")
    archive_result = archive_files(
        downloads_path,
        days=days,
        dry_run=args.dry_run,
        verbose=not args.quiet
    )

    # 최종 요약
    print(f"\n{'=' * 60}")
    print("  [전체 작업 완료]")
    print(f"  - 분류된 파일: {classify_result.moved_files}개")
    print(f"  - 아카이브된 파일: {archive_result.archived_files}개")
    print(f"{'=' * 60}\n")

    return 0


def cmd_status(args: argparse.Namespace) -> int:
    """상태 확인 명령을 처리합니다.

    Args:
        args: 명령줄 인자.

    Returns:
        종료 코드.
    """
    downloads_path = Path(args.path)

    if not downloads_path.exists():
        print(f"\n  [오류] 경로가 존재하지 않습니다: {downloads_path}\n")
        return 1

    print(f"\n{'=' * 60}")
    print("  다운로드 폴더 상태")
    print(f"  경로: {downloads_path}")
    print(f"{'=' * 60}\n")

    # 루트 폴더의 파일 수집
    root_files = get_files_in_directory(downloads_path, recursive=False)
    root_total_size = sum(f.stat().st_size for f in root_files)

    print("  [정리되지 않은 파일]")
    print(f"  - 파일 수: {len(root_files)}개")
    print(f"  - 총 크기: {format_size(root_total_size)}")

    # 아카이브 대상 파일
    archivable = get_archivable_files(downloads_path, ARCHIVE_DAYS)
    archivable_size = sum(f.stat().st_size for f in archivable)

    print(f"\n  [아카이브 대상 ({ARCHIVE_DAYS}일 이상)]")
    print(f"  - 파일 수: {len(archivable)}개")
    print(f"  - 총 크기: {format_size(archivable_size)}")

    # 카테고리 폴더 상태
    print("\n  [카테고리 폴더 현황]")
    categories = get_all_categories()
    for category in categories:
        category_path = downloads_path / category
        if category_path.exists():
            files = list(category_path.iterdir())
            file_count = len([f for f in files if f.is_file()])
            total_size = sum(f.stat().st_size for f in files if f.is_file())
            print(f"  - {category}: {file_count}개 ({format_size(total_size)})")

    # 아카이브 폴더 상태
    archive_path = downloads_path / "Archive"
    if archive_path.exists():
        print("\n  [아카이브 폴더 현황]")
        months = sorted(
            [d for d in archive_path.iterdir() if d.is_dir()],
            reverse=True
        )
        for month_dir in months[:6]:
            file_count = sum(1 for _ in month_dir.rglob("*") if _.is_file())
            total_size = sum(
                f.stat().st_size for f in month_dir.rglob("*") if f.is_file()
            )
            print(f"  - {month_dir.name}: {file_count}개 ({format_size(total_size)})")
        if len(months) > 6:
            print(f"  - ... 외 {len(months) - 6}개 월")

    print()
    return 0


def cmd_history(args: argparse.Namespace) -> int:
    """작업 기록 조회 명령을 처리합니다.

    Args:
        args: 명령줄 인자.

    Returns:
        종료 코드.
    """
    limit = args.limit
    operations = history_manager.list_operations(limit=limit)

    if not operations:
        print("\n  작업 기록이 없습니다.\n")
        return 0

    print(f"\n{'=' * 60}")
    print(f"  작업 기록 (최근 {len(operations)}개)")
    print(f"{'=' * 60}\n")

    print(f"  {'번호':<6} {'시간':<20} {'타입':<10} {'파일 수':>8}")
    print(f"  {'-' * 50}")

    for i, op in enumerate(operations, 1):
        timestamp = op.timestamp[:19].replace("T", " ")
        file_count = len(op.files)
        print(f"  {i:<6} {timestamp:<20} {op.type:<10} {file_count:>6}개")

    print(f"\n  * 'python main.py undo'로 1번 작업을 복구할 수 있습니다.\n")
    return 0


def cmd_undo(args: argparse.Namespace) -> int:
    """마지막 작업 복구 명령을 처리합니다.

    Args:
        args: 명령줄 인자.

    Returns:
        종료 코드.
    """
    dry_run = args.dry_run
    skip_confirm = args.yes

    operation = history_manager.get_last_operation()

    if operation is None:
        print("\n  복구할 작업이 없습니다.\n")
        return 0

    if dry_run:
        print("\n  [시뮬레이션 모드] 실제 복구 없이 결과를 미리 봅니다.\n")

    # 작업 정보 표시
    print(f"\n{'=' * 60}")
    print("  마지막 작업 정보")
    print(f"{'=' * 60}")
    timestamp = operation.timestamp[:19].replace("T", " ")
    print(f"\n  - 작업 시간: {timestamp}")
    print(f"  - 작업 타입: {operation.type}")
    print(f"  - 파일 수: {len(operation.files)}개")
    print(f"  - 대상 경로: {operation.downloads_path}")

    # 확인 요청
    if not skip_confirm and not dry_run:
        print()
        try:
            response = input("  이 작업을 복구하시겠습니까? (y/N): ").strip().lower()
            if response != "y":
                print("\n  복구가 취소되었습니다.\n")
                return 0
        except (KeyboardInterrupt, EOFError):
            print("\n\n  복구가 취소되었습니다.\n")
            return 0

    success = history_manager.undo_last_operation(verbose=True, dry_run=dry_run)
    return 0 if success else 1


def main() -> int:
    """메인 함수.

    Returns:
        종료 코드.
    """
    parser = argparse.ArgumentParser(
        description="Download Organizer - 다운로드 폴더 자동 정리 도구",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
예시:
  python main.py organize                    # 파일을 카테고리별로 분류
  python main.py organize --dry-run          # 분류 결과 미리보기
  python main.py archive                     # 90일 이상 된 파일 아카이브
  python main.py archive --days 30           # 30일 이상 된 파일 아카이브
  python main.py all                         # 분류 + 아카이브 동시 수행
  python main.py status                      # 현재 상태 확인
  python main.py history                     # 작업 기록 조회
  python main.py undo                        # 마지막 작업 복구
        """
    )

    parser.add_argument(
        "--path", "-p",
        default=str(DEFAULT_DOWNLOADS_PATH),
        help=f"다운로드 폴더 경로 (기본값: {DEFAULT_DOWNLOADS_PATH})"
    )

    subparsers = parser.add_subparsers(dest="command", help="실행할 명령")

    # organize 명령
    organize_parser = subparsers.add_parser(
        "organize",
        help="파일을 확장자별 카테고리로 분류"
    )
    organize_parser.add_argument(
        "--dry-run", "-d",
        action="store_true",
        help="실제 이동 없이 결과만 미리보기"
    )
    organize_parser.add_argument(
        "--quiet", "-q",
        action="store_true",
        help="최소한의 출력만 표시"
    )
    organize_parser.set_defaults(func=cmd_organize)

    # archive 명령
    archive_parser = subparsers.add_parser(
        "archive",
        help="오래된 파일을 Archive 폴더로 이동"
    )
    archive_parser.add_argument(
        "--days",
        type=int,
        default=ARCHIVE_DAYS,
        help=f"아카이브 기준 일수 (기본값: {ARCHIVE_DAYS}일)"
    )
    archive_parser.add_argument(
        "--dry-run", "-d",
        action="store_true",
        help="실제 이동 없이 결과만 미리보기"
    )
    archive_parser.add_argument(
        "--quiet", "-q",
        action="store_true",
        help="최소한의 출력만 표시"
    )
    archive_parser.set_defaults(func=cmd_archive)

    # all 명령
    all_parser = subparsers.add_parser(
        "all",
        help="파일 분류와 아카이브를 동시에 수행"
    )
    all_parser.add_argument(
        "--days",
        type=int,
        default=ARCHIVE_DAYS,
        help=f"아카이브 기준 일수 (기본값: {ARCHIVE_DAYS}일)"
    )
    all_parser.add_argument(
        "--dry-run", "-d",
        action="store_true",
        help="실제 이동 없이 결과만 미리보기"
    )
    all_parser.add_argument(
        "--quiet", "-q",
        action="store_true",
        help="최소한의 출력만 표시"
    )
    all_parser.set_defaults(func=cmd_all)

    # status 명령
    status_parser = subparsers.add_parser(
        "status",
        help="다운로드 폴더의 현재 상태 확인"
    )
    status_parser.set_defaults(func=cmd_status)

    # history 명령
    history_parser = subparsers.add_parser(
        "history",
        help="작업 기록 조회"
    )
    history_parser.add_argument(
        "--limit", "-l",
        type=int,
        default=10,
        help="표시할 작업 수 (기본값: 10)"
    )
    history_parser.set_defaults(func=cmd_history)

    # undo 명령
    undo_parser = subparsers.add_parser(
        "undo",
        help="마지막 작업 복구 (파일을 원래 위치로 되돌림)"
    )
    undo_parser.add_argument(
        "--dry-run", "-d",
        action="store_true",
        help="실제 복구 없이 결과만 미리보기"
    )
    undo_parser.add_argument(
        "--yes", "-y",
        action="store_true",
        help="확인 없이 즉시 복구"
    )
    undo_parser.set_defaults(func=cmd_undo)

    args = parser.parse_args()

    print_header()

    if not args.command:
        parser.print_help()
        return 0

    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
