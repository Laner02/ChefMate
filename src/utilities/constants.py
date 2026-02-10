# File for the constants that will be persistant through the app

import os

# General info
VERSION = '0.0.1'

# Paths
USER_FOLDER = os.getenv('LOCALAPPDATA', "")
AUTHOR_FOLDER = os.path.join(USER_FOLDER, 'Laner')
APP_FOLDER = os.path.join(AUTHOR_FOLDER, 'ChefMate')

CONFIG_FILE = os.path.join(APP_FOLDER, 'config.conf')

LOGS_FOLDER = APP_FOLDER + "\\Logs"