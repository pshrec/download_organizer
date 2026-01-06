"""작업 기록 및 복구 관리 모듈.

파일 이동 작업의 히스토리를 저장하고 복구하는 기능을 제공합니다.
"""

import json
import os
import shutil
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

# 상수
HISTORY_DIR = Path.home() / ".download_organizer"
HISTORY_FILE = HISTORY_DIR / "history.json"
HISTORY_VERSION = "1.0"


@dataclass
class FileMove:
    """단일 파일 이동 기록.

    Attributes:
        source: 원본 파일 경로.
        destination: 이동된 파일 경로.
        category: 파일 카테고리.
        file_size: 파일 크기 (바이트).
        file_mtime: 파일 수정 시간 (타임스탬프).
        operation_type: 작업 타입 ('classify' 또는 'archive').
        month_folder: 아카이브 월별 폴더 (archive 작업만 해당).
        age_days: 파일 경과 일수 (archive 작업만 해당).
    """

    source: str
    destination: str
    category: str
    file_size: int
    file_mtime: float
    operation_type: str
    month_folder: Optional[str] = None
    age_days: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        """딕셔너리로 변환합니다.

        Returns:
            None이 아닌 필드만 포함된 딕셔너리.
        """
        return {k: v for k, v in asdict(self).items() if v is not None}


@dataclass
class Operation:
    """작업 기록.

    Attributes:
        id: 작업 고유 ID (UUID).
        timestamp: 작업 시간 (ISO 형식).
        type: 작업 타입 ('organize', 'archive', 'all').
        downloads_path: 다운로드 폴더 경로.
        dry_run: 시뮬레이션 모드 여부.
        files: 이동된 파일 목록.
        summary: 작업 요약 정보.
    """

    id: str
    timestamp: str
    type: str
    downloads_path: str
    dry_run: bool
    files: List[FileMove]
    summary: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        """JSON 저장용 딕셔너리로 변환합니다.

        Returns:
            JSON 직렬화 가능한 딕셔너리.
        """
        return {
            "id": self.id,
            "timestamp": self.timestamp,
            "type": self.type,
            "downloads_path": self.downloads_path,
            "dry_run": self.dry_run,
            "files": [f.to_dict() for f in self.files],
            "summary": self.summary
        }


@dataclass
class HistoryData:
    """히스토리 데이터 컨테이너.

    Attributes:
        version: 히스토리 파일 버전.
        operations: 작업 기록 목록.
    """

    version: str
    operations: List[Operation] = field(default_factory=list)


class HistoryManager:
    """히스토리 관리 클래스.

    작업 기록의 저장, 조회, 복구를 담당합니다.
    """

    def __init__(self) -> None:
        """HistoryManager 인스턴스를 초기화합니다."""
        self.history_file = HISTORY_FILE
        self._ensure_history_dir()

    def _ensure_history_dir(self) -> None:
        """히스토리 디렉토리가 존재하는지 확인하고 생성합니다."""
        HISTORY_DIR.mkdir(parents=True, exist_ok=True)

    def _load_history(self) -> HistoryData:
        """히스토리 파일을 로드합니다.

        Returns:
            로드된 히스토리 데이터. 파일이 없거나 실패 시 빈 데이터 반환.
        """
        if not self.history_file.exists():
            return HistoryData(version=HISTORY_VERSION)

        try:
            with open(self.history_file, "r", encoding="utf-8") as f:
                data = json.load(f)

            operations = []
            for op_data in data.get("operations", []):
                files = [FileMove(**f) for f in op_data["files"]]
                op = Operation(
                    id=op_data["id"],
                    timestamp=op_data["timestamp"],
                    type=op_data["type"],
                    downloads_path=op_data["downloads_path"],
                    dry_run=op_data["dry_run"],
                    files=files,
                    summary=op_data["summary"]
                )
                operations.append(op)

            return HistoryData(
                version=data.get("version", "1.0"),
                operations=operations
            )
        except Exception as e:
            print(f"  [경고] 히스토리 로드 실패: {e}")
            return HistoryData(version=HISTORY_VERSION)

    def _save_history(self, history: HistoryData) -> None:
        """히스토리 파일을 저장합니다.

        Args:
            history: 저장할 히스토리 데이터.

        Raises:
            Exception: 저장 실패 시.
        """
        try:
            data = {
                "version": history.version,
                "operations": [op.to_dict() for op in history.operations]
            }

            with open(self.history_file, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"  [경고] 히스토리 저장 실패: {e}")
            raise

    def save_operation(
        self,
        operation_type: str,
        downloads_path: Path,
        files: List[FileMove],
        dry_run: bool = False,
        summary: Optional[Dict[str, Any]] = None
    ) -> Optional[str]:
        """작업 기록을 저장합니다.

        Args:
            operation_type: 작업 타입 ('organize', 'archive', 'all').
            downloads_path: 다운로드 폴더 경로.
            files: 이동된 파일 목록.
            dry_run: 시뮬레이션 모드 여부.
            summary: 작업 요약 정보.

        Returns:
            저장된 작업 ID. dry_run이거나 파일이 없으면 None.
        """
        # dry_run 모드는 저장하지 않음
        if dry_run:
            return None

        # 파일 이동이 없으면 저장하지 않음
        if not files:
            return None

        try:
            history = self._load_history()

            operation = Operation(
                id=str(uuid.uuid4()),
                timestamp=datetime.now().isoformat(),
                type=operation_type,
                downloads_path=str(downloads_path),
                dry_run=dry_run,
                files=files,
                summary=summary or {}
            )

            history.operations.append(operation)
            self._save_history(history)

            return operation.id

        except Exception as e:
            print(f"  [경고] 작업 기록 저장 실패: {e}")
            return None

    def get_last_operation(self) -> Optional[Operation]:
        """마지막 작업을 조회합니다.

        Returns:
            마지막 작업. 없으면 None.
        """
        history = self._load_history()
        if not history.operations:
            return None
        return history.operations[-1]

    def get_operation_by_id(self, operation_id: str) -> Optional[Operation]:
        """ID로 작업을 조회합니다.

        Args:
            operation_id: 조회할 작업 ID.

        Returns:
            해당 작업. 없으면 None.
        """
        history = self._load_history()
        for op in history.operations:
            if op.id == operation_id:
                return op
        return None

    def list_operations(self, limit: int = 10) -> List[Operation]:
        """최근 작업 목록을 조회합니다.

        Args:
            limit: 반환할 최대 작업 수.

        Returns:
            최근 작업 목록 (최신순).
        """
        history = self._load_history()
        return list(reversed(history.operations[-limit:]))

    def undo_last_operation(
        self,
        verbose: bool = True,
        dry_run: bool = False
    ) -> bool:
        """마지막 작업을 취소하고 파일을 복구합니다.

        Args:
            verbose: 상세 출력 여부.
            dry_run: True면 실제 복구 없이 미리보기만 수행.

        Returns:
            복구 성공 여부.
        """
        operation = self.get_last_operation()

        if operation is None:
            if verbose:
                print("\n  [알림] 취소할 작업이 없습니다.\n")
            return False

        if verbose:
            dry_run_label = "(시뮬레이션)" if dry_run else ""
            print(f"\n{'=' * 60}")
            print(f"  작업 취소 {dry_run_label}")
            print(f"  작업 타입: {operation.type}")
            print(f"  작업 시간: {operation.timestamp}")
            print(f"  파일 수: {len(operation.files)}개")
            print(f"{'=' * 60}\n")

        success_count = 0
        failed_count = 0
        skipped_count = 0

        if verbose:
            print(f"  {'파일명':<40} {'상태':<10}")
            print(f"  {'-' * 50}")

        for file_move in reversed(operation.files):
            source = Path(file_move.source)
            destination = Path(file_move.destination)
            filename = source.name

            # 대상 파일이 존재하지 않으면 건너뜀
            if not destination.exists():
                if verbose:
                    name_display = self._truncate_name(filename, 40)
                    print(f"  {name_display:<40} 건너뜀")
                skipped_count += 1
                continue

            # 원본 위치에 이미 파일이 있으면 충돌 처리
            if source.exists():
                if self._is_same_file(source, destination):
                    # 같은 파일이면 대상만 삭제
                    if not dry_run:
                        destination.unlink()
                    if verbose:
                        name_display = self._truncate_name(filename, 40)
                        status = "중복제거 예정" if dry_run else "중복제거"
                        print(f"  {name_display:<40} {status}")
                    success_count += 1
                    continue
                else:
                    # 다른 파일이면 번호 추가
                    source = self._get_unique_path(source)

            try:
                if not dry_run:
                    source.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(destination), str(source))

                    # 메타데이터 복원
                    if file_move.file_mtime:
                        os.utime(
                            str(source),
                            (file_move.file_mtime, file_move.file_mtime)
                        )

                if verbose:
                    name_display = self._truncate_name(filename, 40)
                    status = "복구 예정" if dry_run else "복구완료"
                    print(f"  {name_display:<40} {status}")
                success_count += 1

            except Exception:
                if verbose:
                    name_display = self._truncate_name(filename, 40)
                    print(f"  {name_display:<40} 실패")
                failed_count += 1

        # 빈 폴더 정리
        if not dry_run:
            self._cleanup_empty_dirs(Path(operation.downloads_path))

        # 결과 출력
        if verbose:
            print(f"\n  {'-' * 50}")
            result_label = "[복구 미리보기]" if dry_run else "[복구 완료]"
            print(f"\n  {result_label}")
            status_label = "복구 예정" if dry_run else "복구 성공"
            print(f"  - {status_label}: {success_count}개")
            if skipped_count > 0:
                print(f"  - 건너뜀: {skipped_count}개")
            if failed_count > 0:
                print(f"  - 복구 실패: {failed_count}개")
            print()

        # 히스토리에서 제거
        if failed_count == 0 and not dry_run:
            try:
                history = self._load_history()
                history.operations = history.operations[:-1]
                self._save_history(history)
            except Exception as e:
                print(f"  [경고] 히스토리 업데이트 실패: {e}")

        return failed_count == 0

    def _truncate_name(self, name: str, max_length: int) -> str:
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

    def _is_same_file(self, path1: Path, path2: Path) -> bool:
        """두 파일이 동일한지 확인합니다.

        Args:
            path1: 첫 번째 파일 경로.
            path2: 두 번째 파일 경로.

        Returns:
            크기와 수정시간이 같으면 True.
        """
        return (
            path1.stat().st_size == path2.stat().st_size and
            abs(path1.stat().st_mtime - path2.stat().st_mtime) < 1
        )

    def _get_unique_path(self, path: Path) -> Path:
        """중복되지 않는 파일 경로를 생성합니다.

        Args:
            path: 원본 경로.

        Returns:
            '_restored_N' 접미사가 붙은 고유 경로.
        """
        base = path.stem
        ext = path.suffix
        counter = 1
        new_path = path
        while new_path.exists():
            new_path = path.parent / f"{base}_restored_{counter}{ext}"
            counter += 1
        return new_path

    def _cleanup_empty_dirs(self, base_path: Path) -> None:
        """빈 디렉토리를 정리합니다.

        Args:
            base_path: 정리할 기준 경로.
        """
        from .config import SYSTEM_FOLDERS

        for folder_name in SYSTEM_FOLDERS:
            folder_path = base_path / folder_name
            if folder_path.exists() and folder_path.is_dir():
                self._remove_empty_dirs_recursive(folder_path)

    def _remove_empty_dirs_recursive(self, path: Path) -> None:
        """재귀적으로 빈 디렉토리를 제거합니다.

        Args:
            path: 정리할 경로.
        """
        if not path.is_dir():
            return

        for child in path.iterdir():
            if child.is_dir():
                self._remove_empty_dirs_recursive(child)

        try:
            if not any(path.iterdir()):
                path.rmdir()
        except OSError:
            pass


# 전역 인스턴스
history_manager = HistoryManager()
