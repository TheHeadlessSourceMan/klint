"""
Main entrypoint
"""
from .klint import Klint


if __name__=="__main__":
    import sys
    if len(sys.argv)<2:
        print("you must specify files to fix")
    else:
        klint=Klint()
        klint.fixFiles(sys.argv[1:])
