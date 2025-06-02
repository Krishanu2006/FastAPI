import React from 'react'
import './SignUp.css'
const SignUp = () => {
  return (
    <div className='container'>
      <form action="">
        <h1>Sign Up</h1>
        <div className="input-box">
          <input type="text" placeholder='First Name' required />
          <input type="text" placeholder='Last Name' required />
        </div>
        <div className="inputBox">
          <input type="text" placeholder='email address' required />
        </div>
        <div className="inputbox">
          <input type="password" placeholder='password' required />
          <input type="password" placeholder='Confirm Password' required />
        </div>
        <div className="acceptpolicy">
          <label><input type="checkbox" />I accept the Terms of Use & Privacy Policy</label>
        </div>
        <button type='submit'>Sign Up</button>

      </form>

    </div>
  )
}

export default SignUp
