import React, { createContext, useContext, useState, ReactNode } from 'react';

interface UIContextType {
  nlQueryText: string;
  setNlQueryText: (text: string) => void;
  pilotSearchText: string;
  setPilotSearchText: (text: string) => void;
}

const UIContext = createContext<UIContextType | undefined>(undefined);

export const UIProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
  const [nlQueryText, setNlQueryText] = useState('');
  const [pilotSearchText, setPilotSearchText] = useState('');

  return (
    <UIContext.Provider value={{ 
      nlQueryText, setNlQueryText, 
      pilotSearchText, setPilotSearchText 
    }}>
      {children}
    </UIContext.Provider>
  );
};

export const useUIState = () => {
  const context = useContext(UIContext);
  if (context === undefined) {
    throw new Error('useUIState must be used within a UIProvider');
  }
  return context;
};
