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
            if BooleanSymbol._verbose==2:
                print('str type')
        elif isinstance(symbol,BooleanSymbol):
            basename = symbol._basename
            if BooleanSymbol._verbose==2:
                print('BooleanSymbol type')
        elif isinstance(symbol,sympy.Symbol):
            basename = symbol.name
            if BooleanSymbol._verbose==2:
                print('sympy.Symbol type')
        else:
            if BooleanSymbol._verbose==2:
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
        s.indefinite = False
        s.index = symIndex
        return s       

    def copy(self):
        return BooleanSymbol(self._basename, self.negated)  
    
    def clone(self):
        return BooleanSymbol(self._basename, self.negated, instance=self.index)     
    
    def complement(self):
        return BooleanSymbol(self._basename, not self.negated)
    
    def __mul__(self,other):
        if BooleanSymbol._verbose==2:
            print("mul override")
            print("typeof(other)=", type(other))
        if other.is_Mul:
            # if other is a product ...
            # ... check existance of negated versions of self, if present return 0
            # ... check existance of self variants, is present just skip
            result = self #sympy.Rational(1)
            other = other.flatten()
            for i in range(len(other.args)):
                arg = other.args[i]
                if self._basename==arg._basename:
                    if self.negated ^ arg.negated:
                        # they are negated of each other
                        return sympy.Rational(0)
                    else:
                        # they are both negated ot both not negated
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
        
    def beval(self,value):
        if self.negated:
            return sympy.Number(1)-sympy.Number(value)
        else:
            return sympy.Number(value)
        
        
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
        if self.negated:
            return f"(~{self._basename})"
        else:
            return self._basename

    
    def __repr__(self):        
        if self.negated:
            return f"(~{self._basename})"
        else:
            return self._basename
    
    def _repr_latex_(self):
        if BooleanSymbol._verbose==2:
            pass
            #print("inside repr_latex")
        if self.negated:
            return r'$\bar{{{_symbol_}}}$'.format(_symbol_=self._basename)
        else:
            return '$' + self._basename +'$'
        
    def _latex(self, printer=None):
        if BooleanSymbol._verbose==2:
            pass
            #print("inside _latex",self.negated)
        if self.negated:
            return r'\bar{{{_symbol_}}}'.format(_symbol_=self._basename)
        else:
            return self._basename 
    
    def asIs(self):
        "non-sufixed/ordinary sympy symbol version of self, !!find better name!"
        if self.negated:
            return sympy.Number(1)-sympy.Symbol(self._basename)
        else:
            return sympy.Symbol(self._basename)
        
class IndefiniteBooleanSymbol(BooleanSymbol):
    def __new__(cls,negate=False,**extraargs):        
        s = BooleanSymbol.__new__(cls,r'\upsilon',negate)
        s.indefinite = True
        return s

class NullBooleanSymbol(BooleanSymbol):
    pass
        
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
    for example n=3 gives following:
    [[0, 0, 0], [0, 0, 1], [0, 1, 0], [0, 1, 1], [1, 0, 0], [1, 0, 1], [1, 1, 0], [1, 1, 1]]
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

def recreateSymbols(expr,syms=None,verbose=False):
    expr_ = expr*1
    if syms==None:
        #syms = expr.free_symbols
        syms = AllSymbols(expr) 
    print(f"{syms=}")

    for sym in syms:
        print(f"re-generating {sym=}")
        expr_ = expr_.replace(lambda s: BooleanClassSelector(s, sym._basename), lambda s : s.copy())
    return expr_



def AllSymbols(expr):
    """
    returns all BooleanSymbol within the 'atoms' of expression 'expr'
    """
    return filter(lambda s: isinstance(s,BooleanSymbol), expr.atoms())    

def UnifySymbols(expr,syms,debug=False):
    """
    converts all 'BooleanSymbol' 'syms' within expression expr to 'common' form
    """
    # added to handle case where syms is not provided to imply that all BooleanSymbols in expr are to be unified 
    if syms==None:
        syms = expr.free_symbols   
    #newsyms = []         
    if debug:
        print(f"in UnifySymbols: {expr=}")
        print(f"in UnifySymbols: {syms=}")
    for sym in syms:
        if debug:
            print(f"in UnifySymbols: {sym=}")
        if isinstance(sym,str):
            basename = sym
        elif isinstance(sym, BooleanSymbol):
            basename = sym._basename
        else:
            #raise TypeError(f"Symbol {sym} is not a string or BooleanSymbol")
            print(f"Warning: Symbol {sym} is not a string or BooleanSymbol")
            print(f"{type(sym)=}")
        if debug:
            print("visiting all " , sym, "s with basename ", basename, "of type ",  type(basename))
            
        #expr = expr.replace(lambda s : BooleanClassSelector(s,basename), lambda s : s.asIs())
        #newsym = sym.copy()
        #newsyms.append(newsym)
        expr = expr.replace(lambda s : BooleanClassSelector(s,basename), lambda s: sym.clone()) # BooleanSymbol(sym._basename, sym.negated, instance=sym.symIndex)
        # note that this construction uses `sym` not `s` to create the new symbol
        if debug:
            print(expr)
    return expr

def solveExpressionForSymbol(expr,sym,rhs=0,verbose=False):
    sym_ = BooleanSymbol(sym)
    e_ = UnifySymbols(expr-sympy.Number(rhs),[sym_])
    if verbose:
        print(f" Unified symbol is {e_}")
    #aux = sympy.Symbol(sym_._basename)
    #sol_ =  sympy.solve([e_],aux)
    #sol_ =  sympy.solve([e_],sympy.Symbol(sym_._basename))
    sol_ =  sympy.solve([e_],sym_)
    if verbose:
        print(f" Solution is {sol_}")
    #print("solution", sol_)
    #return sol_[aux]   
    return e_, sol_

def solveExpressionForSymbol_(expr,sym,rhs=0,verbose=False):
    sym_ = BooleanSymbol(sym)
    e_ = UnifySymbols(expr-sympy.Number(rhs),[sym_])
    if verbose:
        print(f" Unified symbol is {e_}")
    #aux = sympy.Symbol(sym_._basename)
    sol_ =  sympy.solve([e_],sym_)    
    if verbose:
        print(f" Solution is {sol_}")
    #print("solution", sol_)
    return sol_[sym_]   


def BooleanSubs(expr, sym, val):
    """
    substitutes 'sym'='val' within expression 'expr'
    """
    if isinstance(sym, BooleanSymbol):
        sym = sym._basename
    return expr.replace(lambda s : BooleanClassSelector(s,sym), lambda s : s.beval(val), simultaneous=False)

def BooleanExpansion(expr,syms,recreateSymbol=False,verbose=False):
    """
    computes the constituent expansion of expression 'expr' for symbols 'syms'
    returns (expansion,byproducts,constituents,factors)
    """
    vertices = traverseNCube(len(syms))
    #e = UnifySymbols(e,syms)
    if verbose:
        print(vertices)
    expansion = 0
    constituents = []
    factors = []

    byproducts = []
    
    for code in vertices:
        # make a copy of expression to substitute 0,1 s in place of symbols
        expr_ = 1*expr

        # initialize constituent to 1 to accumulate factors of "sym" and "1-sym"
        constituent = 1

        if verbose:
            print( "+"*24 )
            print( "code : ", code )
            print( "initial factor:", expr_ )

        for i in range(len(code)):
            # do the code substitution
            expr_ = BooleanSubs(expr_, syms[i], code[i])
            # recreate symbols if needed
            if recreateSymbol:
                if isinstance(expr_, sympy.Expr):
                    if verbose:
                        print(f"recreating symbols in {expr_}")
                    expr_ = recreateSymbols(expr_,None,verbose=False)
            if code[i]==0:                
                # code=0 => use negation of symbol
                #negation = sympy.Integer(1)-syms[i]                
                if recreateSymbol:
                    # `complement` creates a new object, with a fresh index
                    negation = syms[i].complement()
                else:
                    negation = syms[i].clone()
                    
                if verbose:                    
                    print( "code = 0, multiplying by ", negation  )
                constituent = constituent*negation
            else:
                # code=1 => use symbol as is
                if recreateSymbol:
                    asisCopy = syms[i].copy()   
                else:
                    asisCopy = syms[i].clone()
                if verbose:
                    print( "code = 1, multiplying by ", asisCopy )
                constituent = constituent*asisCopy  # .copy() is not needed as it is a new object   
            if verbose:
                print("factor in loop :", expr_)

        # substitution of 0s,1s is complete now proceed with accumulation of expansion
        # considering special cases of infinite and NaN constituents which correspond 
        # to contradictions and indefinite ~ some

        

        if verbose:
            print("="*24)
            print(f"factor evaluation is completed for {code=}")
            print( "constituent:", constituent )
            print( "factor     :", expr_ )

        if expr_.is_number: # added this part since if expression is not fully expanded then factors may be expressions also
            if expr_.is_infinite:
                byproducts.append(constituent)
            elif expr_ is sympy.nan:
                expansion += (IndefiniteBooleanSymbol() * constituent)
            else:
                expansion += (expr_ * constituent)
        else:
            expansion += (expr_ * constituent)
        factors.append(expr_)
        constituents.append(constituent)
    
    return expansion,byproducts,constituents,factors

def simplifyProduct(P,verbose=0):    
    if verbose>0:
        print("*"*30)
        print("*"*30)
        print("simplifiyProduct is called with")
        print(P)
    if P.is_Mul:
        # if input argument is a multiplication of symbols/expressions ..   
        result = sympy.Number(1)
        #P = P.flatten()
        
        # get Boolean symbols among the arguments of P
        logicalSymbols = list(filter( lambda x : isinstance(x, BooleanSymbol), P.args))

        # get base symbols (strings) from the logical symbols
        basesymbols = set( map(lambda f : f._basename, logicalSymbols) )
        # ... set is used to remove duplicates
        
        if verbose>0:
            print("logical symbols :")
            print(logicalSymbols)
            print("basesymbols:")
            print(basesymbols)
        
        #basesymbols = set(map(lambda f : f._basename, P.atoms())) <= alternative implementation
        
        restOfSymbols = list(filter( lambda x : not isinstance(x, BooleanSymbol), P.args))
        if verbose>0:
            print("rest of symbols:")
            print(restOfSymbols)
        
        # for all base symbols (strings) do the following processing
        for basesymbol in basesymbols:
            if verbose>0:
                print("+"*10)
                print("processing symbol ", basesymbol )
            # for each base symbol (string)

            # determine the negated and not-negated instances of `basesymbol` ...              
            # ... get negated instances of `basesymbol`            
            Psub_neg = list( filter( lambda q : ((q._basename==basesymbol) & (q.negated==True)), logicalSymbols) )
            # ... get not-negated instances of `basesymbol`            
            Psub_pos = list( filter( lambda q : ((q._basename==basesymbol) & (q.negated==False)), logicalSymbols) )

            #Psub_neg = list( filter( lambda q : ((q._basename==basesymbol) & (q.negated==True)) if isinstance(q,BooleanSymbol) else False, logicalSymbols) )
            #Psub_pos = list( filter( lambda q : ((q._basename==basesymbol) & (q.negated==False)) if isinstance(q,BooleanSymbol) else False, logicalSymbols) )
            
            if verbose>0:
                print("negated instances:")
                print(Psub_neg)
                print("non-negated instances:")
                print(Psub_pos)
                          
            # current basesymbol can occur in the product in at most 2 forms: negated and not-negated
            # ... if both forms are present then their product is 0
            # ... if only one form is present then it is a factor
            # ... if neither form is present then it is not a factor    
            newfactor = sympy.Number(1)
            if len(Psub_neg)>0:
                newfactor *= Psub_neg[0]
            if len(Psub_pos)>0:
                newfactor *= Psub_pos[0]
            # existance of both negated and non-negated instances of `basesymbol` in the product is not handled here yet but (performed by __mul__)
            # multiply the result by the new factor
            result *= newfactor
            if verbose>0:
                print("result:")
                print(result)
        
        # now multiply the result by the this function applied (recursively) to the rest of the symbols
        return (result * sympy.Mul(*restOfSymbols))
    else:
        # input argument is not a product so just return it
        
        return P

def productSimplification(e,verbose=0):
    e = sympy.expand(sympy.combsimp(e))
    return e.replace(sympy.Mul, lambda *args:simplifyProduct(sympy.Mul(*args),verbose))


def BooleanExpansionToHTMLTable(constituents,factors,debug=False):
    sall = """<table>
    <caption>all constituents</caption>
    <tr>
    <th>factor</th>
    <th>constituent</th>
    </tr>
    """
    
    snonzero = """<table>
    <caption>nonzero constituents</caption>
    <tr>
    <th>factor</th>
    <th>constituent</th>
    </tr>
    """
    
    szero = """<table>
    <caption>zero constituents</caption>
    <tr>
    <th>factor</th>
    <th>constituent</th>
    </tr>
    """
    
    for i in range(len(factors)):
        if factors[i]!=0:
            if debug:
                print( "-"*25 )
                print( factors[i], "<->", constituents[i] ) 
            snonzero += "<tr>"
            snonzero += "<td>$%s$</td>" % (sympy.latex(factors[i]))
            snonzero += '\n'
            snonzero += "<td>$%s$</td>" % (sympy.latex(constituents[i]))
            snonzero += '\n' 
            snonzero += "</tr>"
            snonzero += "<tr>"
        if factors[i]==0:
            if debug:
                print( "-"*25 )
                print( factors[i], "<->", constituents[i] ) 
            szero += "<tr>"
            szero += "<td>$%s$</td>" % (sympy.latex(factors[i]))
            szero += '\n'
            szero += "<td>$%s$</td>" % (sympy.latex(constituents[i]))
            szero += '\n' 
            szero += "</tr>"
            szero += "<tr>"        
        sall += "<td>$%s$</td>" % (sympy.latex(factors[i]))
        sall += '\n'
        sall += "<td>$%s$</td>" % (sympy.latex(constituents[i]))
        sall += '\n' 
        sall += "</tr>"
    sall += '</table>' 
    szero += '</table>'
    snonzero += '</table>'
    
    return (snonzero,szero,sall)