"""
Since mypy stubbornly does not provide direct
access to its data this is used to provide that
access via (optionally generating and) reading
its output report.
"""
import typing
import subprocess
import datetime
from pathlib import Path
import json
from paths import UrlCompatible,asUrl,FileLocation


def mypy(
    filename:typing.Union[None,str,Path,UrlCompatible]=None,
    sourceCode:typing.Optional[str]=None,
    module:typing.Optional[str]=None,
    package:typing.Optional[str]=None
    )->str:
    """
    invoke mypy type checker
    """
    cmd=['mypy',
        '--show-column-numbers',
        '--show-error-end',
        '--show-absolute-path']
    if module is not None and module:
        cmd.append('-m')
        cmd.append(module)
    if package is not None and package:
        cmd.append('-p')
        cmd.append(package)
    if isinstance(filename,str):
        pass
    elif isinstance(filename,Path):
        filename=str(filename)
    elif filename is not None:
        filename=asUrl(filename)
        if filename.isFile:
            filename=filename.filePath
        else:
            sourceCode=filename.readString()
            filename=None
    if filename is not None and filename:
        cmd.append(str(filename))
    elif sourceCode is not None and sourceCode.strip():
        cmd.append('-c')
        cmd.append(sourceCode)
    else:
        raise Exception('ERR: no code given to run type checking on')
    print(cmd)
    # run it
    po=subprocess.Popen(cmd,shell=True,
        stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    out,err=po.communicate()
    out=out.strip()
    err=err.strip()
    if err:
        raise Exception(err.decode('utf-8',errors="ignore"))
    return out.decode('utf-8')


class MyPyServer:
    """
    mypy can be run as a dewmon server
    that will speed things up a lot.

    TODO: This is experimental.
    """
    class _ServerProcessBucket:
        """
        This is its own class merely to catch
        the delete event when all instances to the
        shared class variable go away.
        """
        _serverProcess:typing.Optional[subprocess.Popen]=None

        @property
        def isRunning(self)->bool:
            """
            is our own server running?
            """
            return self._serverProcess is not None

        def start(self)->bool:
            """
            start our own server
            """
            if self.isRunning:
                return True
            cmd=['dmypy','start']
            self._serverProcess=subprocess.Popen(
                cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE)

        def __del__(self):
            if self._serverProcess is not None:
                cmd=['dmypy','stop']
                po=subprocess.Popen(
                    cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
                _,_=po.communicate()
                if self._serverProcess.returncode is not None:
                    self._serverProcess.terminate()
    _serverProcessBucket=_ServerProcessBucket()

    @property
    def serverIsRunning(self)->bool:
        """
        check to see if there is a server running
        """
        if self._serverProcessBucket.isRunning:
            return True
        cmd=['dmypy','status']
        po=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        out,err=po.communicate()
        print(out)
        raise NotImplementedError()

    def checkFiles(self,
        files:typing.Union[str,Path,typing.Iterable[typing.Union[str,Path]]]):
        """
        recheck the given file or files
        """
        if isinstance(files,(str,Path)):
            files=[files]
        if not self.serverIsRunning:
            self._serverProcessBucket.start()
        cmd=['dmypy','check']
        cmd.extend([str(f) for f in files])
        po=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        out,_=po.communicate()
        print(out)
        raise NotImplementedError()
    check=checkFiles


class MypyWarning:
    """
    A single mypy warning
    """
    def __init__(self,rawString:str):
        self.location:typing.Union[None,FileLocation,int]=None
        self.warning:str=''
        self.severity:str=''
        # parse the rawString
        columns=rawString.split(': ',1)
        # TODO: the filename uses the format
        #       file.py:fromrow:fromcol:torow:tocol
        # instead of
        #       file.py:fromrow-fromcol:torow:tocol
        self.location=FileLocation(columns[0])
        columns=columns[1].split(': ',1)
        if len(columns)>1:
            self.severity=columns[0]
            self.warning=columns[1]
        else:
            self.warning=columns[0]

    def __repr__(self)->str:
        ret=[]
        if self.location is not None:
            if isinstance(self.location,int):
                ret.append('line %d'%self.location)
            else:
                ret.append(repr(self.location))
        ret.append(self.warning)
        return '\n\t'.join(ret)


class MypyReport:
    """
    Since mypy stubbornly does not provide direct
    access to its data this is used to provide that
    access via (optionally generating and) reading
    its output report.
    """
    def __init__(self,
        reportOrPythonFile:typing.Union[None,str,Path,UrlCompatible]=None,
        sourceCode:typing.Optional[str]=None,
        module:typing.Optional[str]=None,
        package:typing.Optional[str]=None):
        """ """
        self.reportOrPythonFile:Path
        self.warnings:typing.List[MypyWarning]=[]
        self.json:typing.Dict[str,typing.Any]={}
        self.assign(reportOrPythonFile,sourceCode,module,package)

    def _getNewestCachedFile(self,
        cacheType:str
        )->typing.Optional[typing.Tuple[Path,datetime.datetime]]:
        """
        Get the newest available cached file of a given type.

        If the file is newer than the newest cache file, returns None
        """
        if self.reportOrPythonFile is None \
            or not self.reportOrPythonFile.endswith('.py'):
            return ''
        filenameShort=self.reportOrPythonFile.stem
        mypyCacheDir=self.reportOrPythonFile.parent
        if not mypyCacheDir.is_dir():
            return ''
        packageName='' # TODO:
        foundReport=None
        foundReportTimestamp=self.reportOrPythonFile.stat().st_mtime
        for subdir in mypyCacheDir:
            f:Path=mypyCacheDir/subdir/packageName\
                /f"{filenameShort}.{cacheType}.json"
            if not f.exists():
                continue
            timestamp=f.stat().st_mtime
            if timestamp>foundReportTimestamp:
                foundReport=f
                foundReportTimestamp=timestamp
        if foundReport is None:
            return None
        return (
            foundReport,
            datetime.datetime.fromtimestamp(
                foundReportTimestamp,
                tz=datetime.timezone.utc))

    def getCachedReport(self
        )->typing.Optional[typing.Dict[str,typing.Any]]:
        """
        Get the report from the mypy cache.
        If there is none, or it is expired, return None.
        """
        result=self._getNewestCachedFile('data')
        if result is None:
            return None
        return json.load(str(result[0]))

    def getCachedReportMetadata(self
        )->typing.Optional[typing.Dict[str,typing.Any]]:
        """
        Get the metadata from the mypy cache.
        If there is none, or it is expired, return None.
        """
        result=self._getNewestCachedFile('meta')
        if result is None:
            return None
        return json.load(str(result[0]))

    def assign(self,
        reportOrPythonFile:typing.Union[None,str,Path,UrlCompatible]=None,
        sourceCode:typing.Optional[str]=None,
        module:typing.Optional[str]=None,
        package:typing.Optional[str]=None):
        """
        assign this to either a json output file, and possibly
        create one if a python file is given
        """
        if reportOrPythonFile is None:
            self._assignMypyOutput(
                mypy(reportOrPythonFile,sourceCode,module,package))
            return
        self.reportOrPythonFile=Path(reportOrPythonFile)
        if self.reportOrPythonFile.suffix==".json":
            self.jsonObj=json.load(str(self.reportOrPythonFile))
        else:
            self._assignMypyOutput(
                mypy(reportOrPythonFile,sourceCode,module,package))

    def _assignMypyOutput(self,mypyOutput:str):
        self.warnings=[]
        lines=mypyOutput.split('\n')
        print(lines[-1])
        for line in lines[0:-1]:
            line=line.strip()
            if not line:
                continue
            self.warnings.append(MypyWarning(line))

    def reload(self):
        """
        reload the data in case it has changed
        """
        self.assign(self.reportOrPythonFile)

    def __repr__(self)->str:
        ret=[repr(warning) for warning in self.warnings]
        return '\n'.join(ret)
MyPyReport=MypyReport


report=MyPyReport('mypyReport.py')
print(report)
