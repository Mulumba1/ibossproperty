import logging
from logging.handlers import RotatingFileHandler
import os


def setup_logging(app):
    # Create a logs directory if it doesn't exist
    log_dir = os.path.join(app.root_path, 'logs')
    os.makedirs(log_dir, exist_ok=True)

    # Set up a rotating file handler
    file_handler = RotatingFileHandler(
        os.path.join(log_dir, 'app.log'),  # use app.log instead of error.log
        maxBytes=1024 * 1024 * 10,  # 10MB
        backupCount=5
    )
    file_handler.setLevel(logging.DEBUG)  # <-- capture DEBUG too

    formatter = logging.Formatter(
        '[%(asctime)s] %(levelname)s in %(module)s: %(message)s'
    )
    file_handler.setFormatter(formatter)

    # Attach to app.logger
    app.logger.addHandler(file_handler)
    app.logger.setLevel(logging.DEBUG)  # <-- allow DEBUG logs
    app.logger.info('Logging setup complete (DEBUG enabled).')
