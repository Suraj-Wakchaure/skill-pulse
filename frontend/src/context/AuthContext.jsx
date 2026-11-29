import React, { createContext, useContext, useState, useEffect} from "react";

const AuthContext = createContext()

export function AuthProvider({children}){
    const [user, setUser] = useState(null);
    const [loading, setLoading] = useState(true);

    useEffect(() =>{
        const savedUser = localStorage.getItem('user');
        const token  = localStorage.getItem('access_token');
        if (savedUser && token){
            setUser(JSON.parse(savedUser));
        } setLoading(false);
    }, []);

    const login = (userData, tokens) =>{
        localStorage.setItem('access_token', tokens.access);
        localStorage.setItem('user', JSON.stringify(userData));
        setUser(userData)
    };

    const logout = () => {
    localStorage.removeItem('access_token');
    localStorage.removeItem('user');
    setUser(null);
    };

    return (
        <AuthContext.Provider value={{user, login, logout, loading}}>
            {!loading && children}
        </AuthContext.Provider>
    );
}

export function useAuth(){
    return useContext(AuthContext);
}