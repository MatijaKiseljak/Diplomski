import { useState, useEffect } from 'react'
import '../App.css'
import { Link } from "react-router-dom";

export function InboxPage() {
  
  const [mails, setMails] = useState([])

  useEffect(() => {
    const loadMails = async () => {
    try {

      const res = await fetch("http://127.0.0.1:8000/api/posts/");
      if (!res.ok) {
        throw new Error("Server vratio grešku");
      }
    const data = await res.json();
    console.log(data);
    setMails(data);  
    }
    
    catch (error)
    {
      console.error("Dogodila se greška:", error.message);
    }
  }

  loadMails();

  }, []);
return (
  <div>
    <h1>Podaci dobavljeni sa backenda</h1>

    {mails.map((mail) => (
      <Link
        key={mail.id}
        to={`/emails/${mail.id}`}
      >
        <div>
          {mail.id}. Naslov: {mail.title}
          <div>Poslao: {mail.sender_email}</div>
        </div>
      </Link>
    ))}
  </div>
);
}

export default InboxPage
