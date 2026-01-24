# -*- coding: utf-8 -*-
"""
Created on Sun Feb 18 17:54:12 2018

@author: tiftikci
1. (17-11-2019)[AA]
    1. converted basestring to str for python 3 
    2. has_key method is replaced with `in`
"""

import sympy

class BooleanSymbol(sympy.Symbol):
    _symbols = {}
    """
    _symbols is a dict of symbol strings as keys and list of integers as the value.
    list values keep currently used integer suffixes. 
    e.g. {'a':[1,2,3],'b':[1,2]}
    used to assign a new/distinct integer suffix whenever a new instance of same
    `basename` is created
    """
    
    _verbose = 0
    
    #_instanceCount = 0
    
    @classmethod
    def _getSlotForBasename(cls,basename,use=False):
        if basename in BooleanSymbol._symbols:
            # instances of symbol `basename` are already created
            
            usedSlots = BooleanSymbol._symbols[basename]
            if BooleanSymbol._verbose==2:
                print("has already table for ", basename, usedSlots)
            
            # look for integers from 0 to max element in 
            for i in range(max(usedSlots)+1):
                if usedSlots.count(i)==0:
                    if use:
                        usedSlots.append(i)
                    return i
            # if exited from above loop without returning then 
            # there is no available index in between, so use next to max
            newSlot = max(usedSlots)+1
            if use:                
                usedSlots.append(newSlot)
            return newSlot
        else:
            # no instance of symbol `basename` created yet
            # so start with index 0
            if use:
                BooleanSymbol._symbols[basename] = [0]
            return 0                    
                
    
    def __new__(cls,symbol,negate=False,**extraargs):        
        # determine basename for different kond of inputs
        if isinstance(symbol,str):
            basename = symbol
        elif isinstance(symbol,BooleanSymbol):
            basename = symbol._basename
        elif isinstance(symbol,sympy.Symbol):
            basename = symbol.name
        else:
            if BooleanSymbol._verbose==1:
                print(symbol, "of type ", type(symbol), " did not fit to any of the source classes !!! ")
            
        #print "basename = <%s>" % (basename,)
        #print "basename type = ", type(basename)
        #print "xxx" , BooleanSymbol._symbols
        
        # force an instance suffix index or determine suffix index automatically
        if 'instance' in extraargs:
            symIndex = extraargs['instance']
        else:
            symIndex = BooleanSymbol._getSlotForBasename(basename,True)

        instanceName = '%s_%d' % (basename,symIndex)
            
        s = sympy.Symbol.__new__( cls, instanceName)
        s._basename = basename
        s.negated = negate
        return s       
    
    def __mul__(self,other):
        if BooleanSymbol._verbose==2:
            print("mul override")
        if other.is_Mul:
            # if other is a product ...
            # ... check existance of negated versions of self, if present return 0
            # ... check existance of self variants, is present just skip
            result = sympy.Rational(1)
            for i in range(len(other.args)):
                arg = other.args[i]
                if self._basename==arg._basename:
                    if self.negated ^ arg.negated:
                        return sympy.Rational(0)
                    else:
                        continue
                else:
                    result *= arg
            return result
        elif isinstance(other, BooleanSymbol):
            # if other is also a BooleanSymbol
            if self._basename==other._basename:
                if self.negated ^ other.negated:
                    return sympy.Rational(0)
                else:
                    return self
            else:
                # if there is no zeroing or unification rule
                return sympy.Mul(self,other)
        else:
            # rest of cases just unhandled yet
            return sympy.Mul(self,other)
        
        
        
    def __pow__(self,pow):
        if BooleanSymbol._verbose==2:
            print( "pow override" )
        # any integer power is equal to self
        return self
        """
        if pow.is_Integer and pow.is_positive:
            return self
        else:
            return sympy.Pow(self, pow)
        """
        
    
    def __str__(self):        
        return self._basename
    
    def __repr__(self):        
        return self._basename
    
    def _repr_latex_(self):
        if BooleanSymbol._verbose==2:
            print("inside repr_latex")
        if self.negated:
            return r'\bar{{{_symbol_}}}'.format(_symbol_=self._basename)
        else:
            return '$' + self._basename +'$'
        
    def _latex(self, printer=None):
        if BooleanSymbol._verbose==2:
            print("inside _latex",self.negated)
        if self.negated:
            return r'\bar{{{_symbol_}}}'.format(_symbol_=self._basename)
        else:
            return self._basename 
    
    def asIs(self):
        "non-sufixed/ordinary sympy symbol version of self, !!find better name!"
        return sympy.Symbol(self._basename)
        
def BooleanClassSelector(x,basename):
    """
    - checks for whether x is both an instance of BooleanSymbol and has given basename
    - to be used to determine a certain "(Boolean) class" symbol (e.g. in filter routine)
    """
    checkClass = isinstance(x,BooleanSymbol)
    
    if checkClass:
        if(x._basename==basename):
            return True
        else:
            return False
    else:
        return False    
    
def traverseNCube(n,debug=False):    
    """
    generates bit codes for n-cube as list of lists
    """
    L = []
    for i in range(2**n):
        l = []
        bitExtractor = 1
        if debug:
            print("_"*10)
        for j in range(n):
            bitDecimal = i & bitExtractor
            bitExtractor = bitExtractor << 1
            if debug:
                print(i, "-> at (", j,") ",bitDecimal>>j)
            #l.append(bitDecimal>>j)
            l.insert(0, bitDecimal>>j)
        if debug:
            print(l)
        L.append(l)
    return L         

def AllSymbols(expr):
    """
    returns all BooleanSymbol within the 'atoms' of expression 'expr'
    """
    return filter(lambda s: isinstance(s,BooleanSymbol), expr.atoms())    

def UnifySymbols(expr,syms,debug=False):
    """
    converts all 'BooleanSymbols' within expression e to 'common' form
    """
    for sym in syms:
        if isinstance(sym,str):
            basename = sym
        elif isinstance(sym, BooleanSymbol):
            basename = sym._basename
        if debug:
            print("visiting " , sym, "with basename ", basename, type(basename))
        expr = expr.replace(lambda s : BooleanClassSelector(s,basename), lambda s : s.asIs())
        if debug:
            print(expr)
    return expr

def BooleanSubs(expr, sym, val):
    """
    substitutes 'sym'='val' within expression 'expr'
    """
    if isinstance(sym, BooleanSymbol):
        sym = sym._basename
    return expr.replace(lambda s : BooleanClassSelector(s,sym), lambda s : val, simultaneous=False)

def BooleanExpansion(expr,syms,verbose=False):
    """
    computes the constituent expansion of expression 'expr' for symbols 'syms'
    """
    vertices = traverseNCube(len(syms))
    #e = UnifySymbols(e,syms)
    if verbose:
        print(vertices)
    expansion = 0
    constituents = []
    factors = []
    
    for code in vertices:
        expr_ = 1*expr
        constituent = 1
        if verbose:
            print( "+"*24 )
            print( "code : ", code )
            print( "initial factor:", expr_ )
        for i in range(len(code)):
            expr_ = BooleanSubs(expr_, syms[i], code[i])
            if code[i]==0:
                negation = sympy.Integer(1)-syms[i]
                if verbose:                    
                    print( "code = 0, multiplying by ", negation  )
                constituent = constituent*negation
            else:
                if verbose:
                    print( "code = 1, multiplying by ", syms[i] )
                constituent = constituent*syms[i]
            if verbose:
                print("factor in loop :", expr_)
        if verbose:
            print( "constituent:", constituent )
            print( "factor     :", expr_ )
        expansion += (expr_ * constituent)                
        factors.append(expr_)
        constituents.append(constituent)
    
    return expansion,constituents,factors