import os
import subprocess
import queue
import ctypes

from .win_api import SHFILEOPSTRUCTW, FO_MOVE, FOF_ALLOWUNDO
from .i18n_manager import i18n

def link_only_worker(source, dest, worker_queue):
    try:
        if os.path.exists(source):
            raise ValueError(i18n.get_string("error_link_source_exists", source=source))
        if not os.path.isdir(dest):
            raise ValueError(i18n.get_string("error_link_dest_not_folder", dest=dest))
        
        # Ensure paths are quoted for mklink command
        subprocess.run(f'mklink /D "{source}" "{dest}"', check=True, shell=True, capture_output=True)
        worker_queue.put({'done': True, 'message': i18n.get_string("success_message_link_only", source=source, dest=dest)})
    except (ValueError, subprocess.CalledProcessError) as e:
        error_msg = e.stderr.decode('cp850', errors='ignore').strip() if isinstance(e, subprocess.CalledProcessError) else str(e)
        worker_queue.put({'done': True, 'error': i18n.get_string("error_could_not_create_link", error_msg=error_msg)})
    except Exception as e:
        worker_queue.put({'done': True, 'error': i18n.get_string("error_unexpected", error_msg=str(e))})

def move_and_link_worker(source, dest, worker_queue, hwnd):
    source_folder_name = os.path.basename(os.path.normpath(source))
    final_dest_path = os.path.join(dest, source_folder_name)

    try:
        # Normalize paths to ensure a standard format and avoid errors.
        # SHFileOperation requires null-terminated strings.
        pFrom = os.path.normpath(source) + '\0\0'
        pTo = os.path.normpath(dest) + '\0\0'

        fileop = SHFILEOPSTRUCTW(
            hwnd=hwnd,
            wFunc=FO_MOVE,
            pFrom=pFrom,
            pTo=pTo,
            fFlags=FOF_ALLOWUNDO,
            fAnyOperationsAborted=False,
            hNameMappings=None,
            lpszProgressTitle=i18n.get_string("status_moving_folder")
        )

        result = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(fileop))

        if result != 0 and fileop.fAnyOperationsAborted: # Only consider fAnyOperationsAborted if result indicates an error
            raise InterruptedError(i18n.get_string("error_move_cancelled_failed"))
        elif result != 0: # If result is non-zero but fAnyOperationsAborted is false, it's an unhandled error
            raise Exception(f"SHFileOperation failed with error code: {result}")

        # If the move operation was successful, create the symbolic link
        worker_queue.put({'status': i18n.get_string("status_creating_link")})
        subprocess.run(f'mklink /D "{source}" "{final_dest_path}"', check=True, shell=True, capture_output=True)
        worker_queue.put({'done': True, 'message': i18n.get_string("success_message_move", source=source, dest=final_dest_path)})

    except (InterruptedError, subprocess.CalledProcessError, Exception) as e:
        error_msg = str(e)
        if isinstance(e, subprocess.CalledProcessError):
            error_msg = i18n.get_string("error_link_creation_failed", error_msg=e.stderr.decode('cp850', errors='ignore').strip())
        else:
            error_msg = i18n.get_string("error_unexpected", error_msg=str(e))
        worker_queue.put({'done': True, 'error': error_msg})