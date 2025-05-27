import React, { useState } from 'react';
import './DropDown.css'
const DropDown = () => {
    const [isOpen,setIsOpen] = useState(false);
    return (
        <div className="dashboard">
            <h2>FrontEnd</h2>
            <div className="dropdown-container">
                <a href="#">Home</a>
                <a href="#">About</a>
                <a href="#">Widgets</a>
                <div className='dropdown' 
                onMouseEnter={()=>setIsOpen(true)}
                onMouseLeave={()=>setIsOpen(false)}
                >
                    <a href="#" className='dropbtn'>Profile ▾</a>
                    {isOpen && (
                        <div className="dropcontent">
                            <a href="#">Settings</a>
                            <a href="#">Account</a>
                            <a href="#">Logout</a>
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
};

export default DropDown;
