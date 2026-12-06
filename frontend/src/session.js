import { createContext, useContext } from 'react';

// { user, enter(sessionResponse), signOut() }, provided by <App>.
export const AuthContext = createContext(null);
export const useAuth = () => useContext(AuthContext);
