from datetime import datetime
import json
import logging
import logging.handlers
import multiprocessing
import msvcrt
import os
import time

from logging.handlers import TimedRotatingFileHandler
from src.utilities import constants

logger = None
handler = None
log_queue = multiprocessing.Queue()
console_handler = None

class ColoredFormatter(logging.Formatter):
    """
    Formatter that adds ANSI color codes based on logging level.
    """

    # ANSI color codes
    COLORS = {
        'DEBUG': '\033[36m',  # Cyan
        'INFO': '\033[32m',  # Green
        'WARNING': '\033[33m',  # Yellow
        'ERROR': '\033[31m',  # Red
        'CRITICAL': '\033[35m'  # Magenta
    }

    # Reset color code
    RESET = '\033[0m'

    def format(self, record):
        # Get normally formatted message
        formatted_message = super().format(record)

        # Add color if level is in our dictionary
        if record.levelname in self.COLORS:
            color_code = self.COLORS[record.levelname]
            formatted_message = f"{color_code}{formatted_message}{self.RESET}"

        return formatted_message

class ProcessSafeTimedRotatingFileHandler(TimedRotatingFileHandler):
    """
    A process-safe version of TimedRotatingFileHandler that handles
    concurrent access from multiple processes on Windows.
    """

    def shouldRollover(self, record):
        """
        Determine if rollover should occur.
        Check against current time.
        """
        t = int(time.time())
        if t >= self.rolloverAt:
            return 1
        return 0

    def doRollover(self):
        """
        Do a rollover with file locking to prevent race conditions on Windows.
        """
        if self.stream:
            self.stream.close()
            self.stream = None

        # Use a lock file to ensure only one process does the rotation
        lock_file = self.baseFilename + '.lock'
        lock_fd = None

        try:
            # Try to acquire an exclusive lock (Windows style)
            lock_fd = open(lock_file, 'w')
            msvcrt.locking(lock_fd.fileno(), msvcrt.LK_NBLCK, 1)

            try:
                # Double-check if rotation is still needed
                currentTime = int(time.time())

                if currentTime < self.rolloverAt:
                    # Another process already did the rotation
                    if not self.delay:
                        self.stream = self._open()
                    return

                # Perform the actual rotation
                dstNow = time.localtime(currentTime)[-1]
                t = self.rolloverAt - self.interval

                if self.utc:
                    timeTuple = time.gmtime(t)
                else:
                    timeTuple = time.localtime(t)
                    dstThen = timeTuple[-1]
                    if dstNow != dstThen:
                        if dstNow:
                            addend = 3600
                        else:
                            addend = -3600
                        timeTuple = time.localtime(t + addend)

                dfn = self.rotation_filename(self.baseFilename + "." + time.strftime(self.suffix, timeTuple))

                # Rotate the file
                if os.path.exists(self.baseFilename):
                    try:
                        if os.path.exists(dfn):
                            os.remove(dfn)
                        os.rename(self.baseFilename, dfn)
                    except (OSError, IOError):
                        pass

                # Delete old backup files
                if self.backupCount > 0:
                    for s in self.getFilesToDelete():
                        try:
                            os.remove(s)
                        except OSError:
                            pass

                # Calculate next rollover time
                newRolloverAt = self.computeRollover(currentTime)
                while newRolloverAt <= currentTime:
                    newRolloverAt = newRolloverAt + self.interval

                # Adjust for DST
                if (self.when == 'MIDNIGHT' or self.when.startswith('W')) and not self.utc:
                    dstAtRollover = time.localtime(newRolloverAt)[-1]
                    if dstNow != dstAtRollover:
                        if not dstNow:
                            addend = -3600
                        else:
                            addend = 3600
                        newRolloverAt += addend

                self.rolloverAt = newRolloverAt

            finally:
                # Release the lock
                try:
                    msvcrt.locking(lock_fd.fileno(), msvcrt.LK_UNLCK, 1)
                except:
                    pass

        except IOError:
            # Another process has the lock, just skip rotation
            # The file was likely already rotated by another process
            pass
        finally:
            if lock_fd:
                try:
                    lock_fd.close()
                except:
                    pass

        # Reopen the stream
        if not self.delay:
            self.stream = self._open()

def get_global_config_data() -> dict | None:
    """Loads the global config file

    Returns:
        json|None: The global config file in json format or None if an error has occurred.
    """
    if not os.path.exists(constants.CONFIG_FILE):
        #TODO Messagebox or info
        return None

    with open(constants.CONFIG_FILE) as f:
        try:
            return json.load(f)
        except Exception as ex:
            #TODO Messagebox or info
            return None

def supports_color():
    """
    Check if the terminal supports ANSI color codes.

    Returns:
        bool: True if terminal supports colors, False otherwise
    """
    import os
    import sys

    # On Windows, check if ANSI can be enabled or if colorama is available
    if os.name == 'nt':
        try:
            # Try to enable ANSI colors on Windows 10+
            import ctypes
            kernel32 = ctypes.windll.kernel32
            kernel32.SetConsoleMode(kernel32.GetStdHandle(-11), 7)
            return True
        except:
            # If that fails, try using colorama
            try:
                import colorama
                colorama.init()
                return True
            except ImportError:
                return False

    # On Unix/Linux systems, check if it's a terminal
    return hasattr(sys.stdout, 'isatty') and sys.stdout.isatty()


def log_startup(enable_colors: bool = True):
    global logger
    global handler
    global console_handler

    logger = logging.getLogger("main_log")

    # Clear any existing handlers to avoid duplicates
    logger.handlers.clear()


    global_config = get_global_config_data()
    if global_config is None:
        # TODO Messagebox or info
        return
    if 'log' not in global_config:
        # TODO Messagebox or info
        return
    log_config = global_config['log']

    # File handler for rotating log files
    handler = ProcessSafeTimedRotatingFileHandler(log_config['log_location'] + "/Application_log.log", 'midnight', 1,
                                       backupCount=log_config['log_backup_count'])

    handler.suffix = "%Y-%m-%d"

    # Console handler for stdout output
    console_handler = logging.StreamHandler()

    # Queue handler for multiprocessing support
    queue_handler = logging.handlers.QueueHandler(log_queue)
    queue_handler.setLevel(logging.DEBUG)
    logger.addHandler(queue_handler)

    # Set up formatters
    file_formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')

    # Use colored formatter for console if enabled and supported
    if enable_colors and supports_color():
        console_formatter = ColoredFormatter('%(asctime)s - %(levelname)s - %(message)s')
    else:
        console_formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')

    queue_formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')

    handler.setFormatter(file_formatter)
    console_handler.setFormatter(console_formatter)
    queue_handler.setFormatter(queue_formatter)

    # Set logging level
    logger.setLevel(log_config['log_level'])

    # Add all handlers to logger
    logger.addHandler(handler)
    logger.addHandler(console_handler)


def update_config():
    global logger
    global handler
    global console_handler

    global_config = get_global_config_data()

    if global_config is None:
        #TODO Messagebox or info
        return
    
    if 'log' not in global_config:
        #TODO Messagebox or info
        return
    
    log_config = global_config['log']

    if logger is not None and 'log_level' in log_config:
        logger.setLevel(log_config['log_level'])

    if handler is not None and 'log_backup_count' in log_config:
        handler.backupCount = log_config['log_backup_count']

    # Console handler doesn't need backup count, but we can set its level if needed
    if console_handler is not None:
        console_handler.setLevel(int(log_config['log_level']))

def set_console_colors(enabled: bool = True):
    """
    Enable or disable colors in console output.

    Args:
        enabled (bool): If True, enables colors. If False, uses normal formatting.
    """
    global console_handler

    if console_handler is not None:
        if enabled and supports_color():
            colored_formatter = ColoredFormatter('%(asctime)s - %(levelname)s - %(message)s')
            console_handler.setFormatter(colored_formatter)
        else:
            normal_formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
            console_handler.setFormatter(normal_formatter)


def print_debug(text: str):
    global logger
    update_config()
    if logger is not None and is_debug():
        logger.debug(text)


def is_debug():
    global logger
    update_config()
    return logger is not None and logger.isEnabledFor(logging.DEBUG)


def print_info(text: str):
    global logger
    update_config()
    if logger is not None and is_info():
        logger.info(text)


def is_info():
    global logger
    update_config()
    return logger is not None and logger.isEnabledFor(logging.INFO)


def print_warning(text: str):
    global logger
    update_config()
    if logger is not None and is_warning():
        logger.warning(text)


def is_warning():
    global logger
    update_config()
    return logger is not None and logger.isEnabledFor(logging.WARNING)


def print_error(text: str):
    global logger
    update_config()
    if logger is not None and is_error():
        logger.error(text)


def is_error():
    global logger
    update_config()
    return logger is not None and logger.isEnabledFor(logging.ERROR)


def print_critical(text: str):
    global logger
    update_config()
    if logger is not None and is_critical():
        logger.critical(text)


def is_critical():
    global logger
    update_config()
    return logger is not None and logger.isEnabledFor(logging.CRITICAL)

def set_console_only_mode(enabled: bool = True):
    """
    Enable or disable console-only logging mode.
    Useful for testing or when file logging is not available.

    Args:
        enabled (bool): If True, only console logging will be active.
                       If False, both file and console logging will be active.
    """
    global logger
    global handler
    global console_handler

    if logger is not None:
        if enabled:
            # Remove file handler, keep console handler
            if handler in logger.handlers:
                logger.removeHandler(handler)
        else:
            # Add file handler back if it's not present
            if handler is not None and handler not in logger.handlers:
                logger.addHandler(handler)


def get_log_handlers_info():
    """
    Get information about current log handlers.
    Useful for debugging logging configuration.

    Returns:
        dict: Information about active handlers
    """
    global logger

    if logger is None:
        return {"status": "logger not initialized"}

    handlers_info = {
        "logger_level": logger.level,
        "handlers_count": len(logger.handlers),
        "handlers": []
    }

    for handler in logger.handlers:
        handler_info = {
            "type": type(handler).__name__,
            "level": handler.level,
            "formatter": type(handler.formatter).__name__ if handler.formatter else "None"
        }

        if hasattr(handler, 'baseFilename'):
            handler_info["file"] = handler.baseFilename

        handlers_info["handlers"].append(handler_info)

    return handlers_info