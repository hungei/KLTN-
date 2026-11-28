import React, { createContext, useState, useContext } from 'react';

const CompareContext = createContext();

export const useCompare = () => {
  const ctx = useContext(CompareContext);
  if (!ctx) {
    return {
      compareList: [],
      compareItems: [],
      addCompare: () => {},
      removeCompare: () => {},
      clearCompare: () => {},
      isInCompare: () => false,
      toggleCompare: () => {}
    };
  }
  return ctx;
};

export const CompareProvider = ({ children }) => {
  const [compareList, setCompareList] = useState([]);

  const addCompare = (product) => {
    if (!product) return;
    const pId = product.id || product._id;
    if ((compareList || []).length < 4 && !(compareList || []).find((p) => (p.id || p._id) === pId)) {
      setCompareList([...(compareList || []), product]);
    }
  };

  const removeCompare = (productId) => {
    setCompareList((compareList || []).filter((p) => (p.id || p._id) !== productId));
  };

  const clearCompare = () => setCompareList([]);

  const isInCompare = (productId) => {
    return (compareList || []).some((p) => (p.id || p._id) === productId);
  };

  const toggleCompare = (product) => {
    if (!product) return;
    const pId = product.id || product._id;
    if (isInCompare(pId)) {
      removeCompare(pId);
    } else {
      addCompare(product);
    }
  };

  const list = compareList || [];

  return (
    <CompareContext.Provider
      value={{
        compareList: list,
        compareItems: list,
        addCompare,
        removeCompare,
        clearCompare,
        isInCompare,
        toggleCompare
      }}
    >
      {children}
    </CompareContext.Provider>
  );
};
