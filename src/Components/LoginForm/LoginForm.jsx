import React from 'react';
import './LoginForm.css';
import { Link , useNavigate} from 'react-router-dom';
const LoginForm = () => {
  const navigate = useNavigate();

  const handleSubmit = (e) => {
    e.preventDefault();

    // Optional: Add real login logic here
    // For now, just navigate after "successful" login
    navigate('/DropDown');
  };
  return (
    <div className='wrapper'>
      <form onSubmit={handleSubmit}>
        <h1>Login</h1>
        <div className="input-box">
            <div className='text'>Email Address</div>
            <input type="text" placeholder='username' required />
        </div>
        <div className="input-box">
            <div className='text'>Password</div>
            <input type="password" placeholder='password' required />
        </div>
        <div className="remember-forgot">
            <label><input type='checkbox'/>Remember me</label>
            <Link to="/forgot-password">Forgot Password</Link>
        </div>
        <button type="submit">Login</button>
        <div className="register-link">
            <p>Don't have an account?</p>
            <Link to="/signup">Sign up</Link>
        </div>
      </form>
    </div>
  )
}

export default LoginForm
