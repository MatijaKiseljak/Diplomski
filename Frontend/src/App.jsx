import { useState, useEffect } from 'react'
import './App.css'

function App() {
  
  const [mails, setMails] = useState([])

  useEffect(() => {
    const loadMails = async () => {
    const res = await fetch("http://127.0.0.1:8000/api/posts/");
      if (!res.ok) {
        throw new Error("Server vratio grešku");
      }
    const data = await res.json();
    console.log(data);
    setMails(data);  


  loadMails();

  }, []);
  return (
    <>
        <h1>Inbox</h1>
        <p>Testni tekst</p>
    </>
  )
}

export default App
