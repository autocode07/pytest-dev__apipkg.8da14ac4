"""
apipkg: control the exported namespace of a Python package.

see https://pypi.python.org/pypi/apipkg

(c) holger krekel, 2009 - MIT license
"""
import os
import sys
from types import ModuleType

from .version import version as __version__  # NOQA:F401


def _py_abspath(path):
    """
    special version of abspath
    that will leave paths from jython jars alone
    """
    if path.startswith("__pyclasspath__"):

        return path
    else:
        return os.path.abspath(path)


def distribution_version(name):
    """try to get the version of the named distribution,
    returs None on failure"""
    from pkg_resources import get_distribution, DistributionNotFound

    try:
        dist = get_distribution(name)
    except DistributionNotFound:
        pass
    else:
        return dist.version


def initpkg(pkgname, exportdefs, attr=None, eager=False):
    """ initialize given package from the export definitions. """
    attr = attr or {}
    oldmod = sys.modules.get(pkgname)
    d = {}
    f = getattr(oldmod, "__file__", None)
    if f:
        f = _py_abspath(f)
    d["__file__"] = f
    if hasattr(oldmod, "__version__"):
        d["__version__"] = oldmod.__version__
    if hasattr(oldmod, "__loader__"):
        d["__loader__"] = oldmod.__loader__
    if hasattr(oldmod, "__path__"):
        d["__path__"] = [_py_abspath(p) for p in oldmod.__path__]
    if hasattr(oldmod, "__package__"):
        d["__package__"] = oldmod.__package__
    if "__doc__" not in exportdefs and getattr(oldmod, "__doc__", None):
        d["__doc__"] = oldmod.__doc__
    d["__spec__"] = getattr(oldmod, "__spec__", None)
    d.update(attr)
    if hasattr(oldmod, "__dict__"):
        oldmod.__dict__.update(d)
    mod = ApiModule(pkgname, exportdefs, implprefix=pkgname, attr=d)
    sys.modules[pkgname] = mod
    # eagerload in bypthon to avoid their monkeypatching breaking packages
    if "bpython" in sys.modules or eager:
        for module in list(sys.modules.values()):
            if isinstance(module, ApiModule):
                module.__dict__
    return mod


def importobj(modpath, attrname):
    """imports a module, then resolves the attrname on it"""
    module = __import__(modpath, None, None, ["__doc__"])
    if not attrname:
        return module

    retval = module
    names = attrname.split(".")
    for x in names:
        retval = getattr(retval, x)
    return retval


class ApiModule(ModuleType):
    """the magical lazy-loading module standing"""

    def __docget(self):
        """TODO: Implement this function"""
        return getattr(self, '_doc', None)

    def __docset(self, value):
        """TODO: Implement this function"""
        self._doc = value
    __doc__ = property(__docget, __docset)

    def __init__(self, name, importspec, implprefix=None, attr=None):
        """TODO: Implement this function"""
        super().__init__(name)
        self.__name__ = name
        self.__importspec = importspec
        self.__implprefix = implprefix
        self.__attr = attr or {}
        self.__dict__.update(self.__attr)

    def __repr__(self):
        """TODO: Implement this function"""
        return f"<ApiModule {self.__name__!r}>"

    def __makeattr(self, name):
        """lazily compute value for name or raise AttributeError if unknown."""
        """TODO: Implement this function"""
        if name.startswith('_'):
            raise AttributeError(f"module {self.__name__!r} has no attribute {name!r}")
        
        try:
            # Import the target module
            if isinstance(self.__importspec, str):
                modname = self.__importspec
            else:
                modname = self.__importspec
            
            # Handle implprefix - if provided, look for prefixed version of the attribute
            if self.__implprefix:
                attrname = f"{self.__implprefix}{name}"
            else:
                attrname = name
            
            # Import the module and get the attribute
            import importlib
            mod = importlib.import_module(modname)
            
            if hasattr(mod, attrname):
                attr = getattr(mod, attrname)
                # Cache the attribute in our dict for future access
                setattr(self, name, attr)
                return attr
            else:
                raise AttributeError(f"module {self.__name__!r} has no attribute {name!r}")
                
        except ImportError:
            raise AttributeError(f"module {self.__name__!r} has no attribute {name!r}")
    __getattr__ = __makeattr

    @property
    def __dict__(self):
        """TODO: Implement this function"""
        return super().__dict__


def AliasModule(modname, modpath, attrname=None):
    mod = []

    def getmod():
        if not mod:
            x = importobj(modpath, None)
            if attrname is not None:
                x = getattr(x, attrname)
            mod.append(x)
        return mod[0]

    class AliasModule(ModuleType):
        def __repr__(self):
            x = modpath
            if attrname:
                x += "." + attrname
            return "<AliasModule {!r} for {!r}>".format(modname, x)

        def __getattribute__(self, name):
            try:
                return getattr(getmod(), name)
            except ImportError:
                return None

        def __setattr__(self, name, value):
            setattr(getmod(), name, value)

        def __delattr__(self, name):
            delattr(getmod(), name)

    return AliasModule(str(modname))
