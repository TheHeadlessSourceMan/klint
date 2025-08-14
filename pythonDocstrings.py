"""
Info about a function from its inspect signature and its docstring
"""
import typing
import inspect
import re


class PythonDocstringParameter:
    """
    Info about a particular function parameter and its docstring

    If there is no name, it is a return value
    """
    def __init__(self,
        memberOf:"PythonFunctionDocstring",
        name:str,
        docString:str,
        inspectParameter:typing.Union[None,inspect.Parameter,typing.Any]=None):
        """ """
        self.memberOf=memberOf
        self.name=name
        self.typeHint=''
        self.defaultValue=None
        if inspectParameter is not None:
            if isinstance(inspectParameter,inspect.Parameter):
                self.typeHint=inspectParameter.annotation
                self.defaultValue=inspectParameter.default
            else:
                self.typeHint=inspectParameter
        self._docString=docString

    @property
    def docString(self):
        """
        docStr is read only
        """
        return self._docString

    def __repr__(self):
        if self.name:
            label='Parameter'
        else:
            label='Return Value'
        ret=[label]
        for k,v in self.__dict__.items():
            if k not in ('memberOf'):
                ret.append(f"{k}={v}")
        return '\n\t'.join(ret)


class PythonFunctionDocstring:
    """
    Info about a function from its inspect signature and its docstring

    NOTE: once bound to a function, calling the object
    will call the function eg:
        ps=PythonFunctionDocstring(my_function)
        ps(1,2,3)
    is the same as:
        my_function(1,2,3)
    """
    def __init__(self,fnOrDocstring=typing.Union[str,typing.Callable]):
        self._fn:typing.Optional[typing.Callable]=None
        self.call:typing.Optional[typing.Callable]=None
        self.__call__:typing.Optional[typing.Callable]=None
        self.name:str=''
        self.description:str=''
        self.docString:str=''
        self.parameters:typing.Dict[str,PythonDocstringParameter]={}
        self.returnVal:typing.Optional[PythonDocstringParameter]=None
        self.assign(fnOrDocstring)

    def clear(self):
        """
        Clear the value of this object
        """
        self._fn=None
        self.call=None
        self.__call__=None
        self.name=''
        self.description=''
        self.docString=''
        self.parameters={}
        self.returnVal=None

    def assign(self,fnOrDocstring=typing.Union[str,typing.Callable]):
        """
        Assign the value of this object
        """
        self.clear()
        sig:typing.Optional[inspect.Signature]=None
        if not isinstance(fnOrDocstring,str):
            self._fn=fnOrDocstring
            self.call=self._fn
            self.__call__=self._fn
            sig=inspect.signature(fnOrDocstring)
            self.docString=fnOrDocstring.__doc__
        else:
            self.docString=fnOrDocstring
        # figure out what the docstring says about parameters
        returnDocstring=''
        paramDocstrings:typing.Dict[str,str]={}
        self.docString=inspect.cleandoc(self.docString)
        parts=re.split(r"""^\s*:""",
            self.docString,flags=re.DOTALL|re.MULTILINE)
        if len(parts)>1:
            for part in parts[1:]:
                kv=part.split(':',1)
                typeName=kv[0].split(maxsplit=1)
                partType=typeName[0]
                if partType=='param':
                    paramDocstrings[typeName[1]]=kv[1].strip()
                elif partType=='return':
                    returnDocstring=kv[1].strip()
                else:
                    print(f'WARN: unsure how to interpret ":{kv[0]}:"')
                #elif partType=='return':
        self.description=parts[0].strip()
        if sig is not None:
            # if there is a function signature, base order on that
            for parameterName,parameterInfo in sig.parameters.items():
                self.parameters[parameterName]=PythonDocstringParameter(self,
                    parameterName,paramDocstrings.get(parameterName,''),
                    parameterInfo)
            self.returnVal=PythonDocstringParameter(self,
                '',returnDocstring,sig.return_annotation)
        else:
            for parameterName,paramDocstring in paramDocstrings:
                self.parameters[parameterName]=PythonDocstringParameter(self,
                    parameterName,paramDocstring)
            self.returnVal=PythonDocstringParameter(self,
                    '',returnDocstring)

    def __repr__(self):
        ret=[self.name,f'"""{self.description}"""']
        for parameter in self.parameters.values():
            ret.append(repr(parameter))
        if self.returnVal is not None:
            ret.append(repr(self.returnVal))
        return '\n'.join(ret)


def testTarget(foo:str,bar:int=7)->typing.Tuple[int,int]:
    """
    This is a test target data to test if the thing works

    :param bar: this is the bar parameter
    :param foo: this is the foo parameter
        which some fool put in the wrong order
    :return: returns a tuple
    """
    return (len(foo),bar)

pd=PythonFunctionDocstring(testTarget)
print(pd)
