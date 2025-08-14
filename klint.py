"""
A lint formatter tool
"""
import typing
import os
import shutil
import re
import hashlib
from pathlib import Path
from glob import glob
import traceback


class Klint:
    """
    A lint formatter tool
    """
    def __init__(self,
        commaLook:str=',',
        mathLook:str='*',
        mathOperators:str='<>*/+-=',
        convertTabsTo:str='    ',
        maxLineLength:int=80):
        """ """
        self.commaLook=commaLook
        self.mathLook=mathLook
        self.mathOperators=mathOperators
        self.convertTabsTo=convertTabsTo
        self.maxLineLength=maxLineLength

    def removeTrailingWhitespace(self,doc:str)->str:
        """
        remove trailing whitespace for each line
        """
        return '\n'.join([line.rstrip() for line in doc.split('\n')])

    def addTrailingWhitespace(self,doc:str)->str:
        """
        add trailing whitespace to end of document
        """
        if doc and doc[-1]=='\n':
            return doc
        return doc+'\n'

    def convertTabs(self,doc:str)->str:
        """
        convert tabs to (usually) spaces
        """
        if not self.convertTabsTo or self.convertTabsTo=='\t':
            return doc
        ret=[]
        for line in doc.split('\n'):
            bare=line.lstrip()
            if not bare:
                ret.append(line)
            else:
                leadingSpace=line[0:len(line)-len(bare)]
                ret.append(leadingSpace.replace('\t',self.convertTabsTo)+bare)
        return '\n'.join(ret)

    def doCommaLook(self,doc:str)->str:
        """
        convert commas to look a certain way
        """
        if not self.commaLook:
            return doc
        return re.sub(r'\s*,\s*',self.commaLook,doc)

    def doMathLook(self,doc:str)->str:
        """
        convert math to look a certain way
        """
        if not self.mathOperators:
            return doc
        mathOperators=re.escape(self.mathOperators)
        return re.sub(r'\s*(['+mathOperators+r']+)\s*',r'\1',doc)

    def fixLineTooLong(self,doc:str)->str:
        """
        fix lines that are too long (this can never fix everything,
        but it can eliminate a lot of busy work)
        """
        # TODO: this is complicated and will require heavy-duty parsing
        # because the action is different whether the overflowing line
        # is code, a comment, within function parameters, a string, etc
        return doc

    def fix(self,doc:str)->str:
        """
        perform all the fixes
        """
        doc=self.doCommaLook(doc)
        doc=self.doMathLook(doc)
        doc=self.removeTrailingWhitespace(doc)
        doc=self.convertTabs(doc)
        doc=self.addTrailingWhitespace(doc)
        doc=self.fixLineTooLong(doc)
        return doc

    def fixFile(self,filename:typing.Union[str,Path]):
        """
        Fix a single file
        """
        with open(filename,"r",encoding="utf-8") as f:
            doc=f.read()
        if not doc:
            return
        hashBefore=hashlib.sha1(doc.encode('utf-8'))
        doc=self.fix(doc)
        hashAfter=hashlib.sha1(doc.encode('utf-8'))
        if hashAfter!=hashBefore:
            print(f'fixed "{filename}"')
            shutil.copy(filename,str(filename)+'.klint.bak')
            with open(filename,"w",encoding="utf-8") as f:
                f.write(doc)

    def fixFiles(self,
        filenames:typing.Union[
            str,Path,typing.Iterable[typing.Union[str,Path]]],
        useGlob:bool=True,
        recursive:bool=True):
        """
        fix a whole lot of files
        """
        def fixOne(filename:typing.Union[str,Path],useGlob:bool):
            if isinstance(filename,Path):
                filename=str(filename)
            if useGlob:
                fixMany(glob(filename),False)
            if os.path.isdir(filename) and filename[0]!='.':
                if recursive:
                    filenames=[]
                    for childFilename in os.listdir(filename):
                        filenames.append(os.sep.join((filename,childFilename)))
                    fixMany(filenames,useGlob)
            elif filename.endswith('.py'):
                try:
                    self.fixFile(filename)
                except Exception as e:
                    print(f'ERR: fixing "{filename}"')
                    traceback.print_exception(e)
        def fixMany(filenames:typing.Iterable[typing.Union[str,Path]],useGlob:bool):
            for filename in filenames:
                if isinstance(filename,str):
                    fixOne(filename,useGlob)
                elif isinstance(filename,Path):
                    fixOne(str(filename),False)
                else:
                    fixMany(filename,useGlob)
        if isinstance(filenames,(str,Path)):
            fixOne(filenames,useGlob)
        else:
            fixMany(filenames,useGlob)


if __name__=="__main__":
    import sys
    if len(sys.argv)<2:
        print("you must specify files to fix")
    else:
        klint=Klint()
        klint.fixFiles(sys.argv[1:])
