import { useState, useEffect } from 'react'
import '../App.css'
import { Link, useParams } from "react-router-dom";

function EmailDetailPage() {
  
  const { id } = useParams(); 
  const [mail, setMail] = useState(null); /*vise nije [], sad mora biti null*/
  const [error, setError] = useState(null);

  useEffect(() => {
    const loadMail = async () => {
    try {

      const res = await fetch(`http://127.0.0.1:8000/api/posts/${id}/`); /*obavezno znak dolara*/
      if (!res.ok) {
        throw new Error("Greška pri dohvaćanju maila");
      }
    const data = await res.json();
    console.log(data);
    setMail(data);  
    }
    
    catch (error)
    {
      setError(error.message);
    }
  }

  loadMail();

  }, [id]);

if (error) return <p>{error}</p>;
if (!mail) return <p>Učitavanje...</p>;

return (
  <div>
    <h2>Detalji maila</h2>
    <p><strong>ID:</strong> {mail.id}</p>
    <p><strong>Naslov:</strong> {mail.title}</p>
    <p><strong>Pošiljatelj:</strong> {mail.sender_email}</p>
    <p><strong>Tekst:</strong> {mail.content}</p>
    <p><strong>Odgovor:</strong> {mail.response}</p>
    <div>
    <Link to="http://localhost:5173/">Lista mailova</Link>
    </div>  
  </div>
  
  
);
}

export default EmailDetailPage
