
import { createContext, useContext, useState } from 'react';

const FormSettingsContext = createContext(null);

export function FormSettingsProvider({ children }) {
  const [noValidate, setNoValidate] = useState(true);

  function toggleNoValidate() {
    setNoValidate(current => !current);
  }

  return (
    <FormSettingsContext.Provider
      value={{
        noValidate,
        setNoValidate,
        toggleNoValidate,
      }}
    >
      {children}
    </FormSettingsContext.Provider>
  );
}

export function useFormSettings() {
  const context = useContext(FormSettingsContext);

  if (!context) {
    throw new Error(
      'useFormSettings must be used inside FormSettingsProvider'
    );
  }

  return context;
}
