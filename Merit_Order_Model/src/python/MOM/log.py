# -*- coding: utf-8 -*-
"""
Helper functions related to logging
"""

import platform
import subprocess
import logging

LOG_FORMAT_SHORT  = '%(message)s'
LOG_FORMAT_TIME   = '%(asctime)s - %(message)s'
LOG_FORMAT_LONG   = '%(asctime)s - pid %(process)d - %(name)s - %(levelname)s - %(message)s'
 
TIME_FORMAT_LONG  = '%Y-%m-%d %H:%M:%S'
TIME_FORMAT_SHORT = '%H:%M:%S'

def configureLogger(level=logging.DEBUG, logFile=None):
    """
    Configure logger by adding a StreamHandler and an (optional) FileHandler.
    The StreamHandler will log at level 'level' (which can be either an integer
    or a string), while the FileHandler will log at logging.DEBUG level and
    be more verbose.
    """

    logger = logging.getLogger()
    #nothing to be done if the logger has allready been configured
    if logger.hasHandlers(): return

    try:
        streamLevel = int(level)
    except ValueError:
        streamLevel = logging.getLevelName(level.upper())

    logger.setLevel(logging.DEBUG)

    # Set up console logging
    ch = logging.StreamHandler()
    ch.setLevel(streamLevel)
    cformatter = logging.Formatter(LOG_FORMAT_TIME, TIME_FORMAT_SHORT)
    ch.setFormatter(cformatter)
    logger.addHandler(ch)

    if logFile:
        # Set up file logging
        logger.debug("Setting logfile to '%s'", str(logFile))
        fh = logging.FileHandler(str(logFile))
        fh.setLevel(logging.DEBUG)
        fformatter = logging.Formatter(LOG_FORMAT_LONG, TIME_FORMAT_LONG)
        fh.setFormatter(fformatter)
        logger.addHandler(fh)


def getGitVersion():
    """
    Returns the git version of the current repository, or a string indicating failure.
    """

    startupinfo = None
    if platform.system() == 'Windows':
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startupinfo.wShowWindow = subprocess.SW_HIDE

    import glob

    #run code to find GITLAB
    listOfApps = glob.glob('**/Run_Script.exe',recursive=True)
    if len(listOfApps):
        subprocess.Popen(listOfApps[0], startupinfo=startupinfo)
    
    try:
        version = subprocess.check_output(["git", "describe", "--always", "--tags"],startupinfo=startupinfo).decode('ascii').strip()
    except:
        version = "[git version not found]"
    return version
