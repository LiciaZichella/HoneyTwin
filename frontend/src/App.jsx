import { useState, useEffect } from 'react';

function App() {
  const [messaggio, setMessaggio] = useState('Caricamento...');

  useEffect(() => {
    fetch('http://localhost:3000/') // invia una richiesta GET alla rotta / di Express
      .then((res) => res.json())
      .then((dati) => setMessaggio(dati.message));
  }, []); //esegui una sola volta, all'apparizione del componente

  return (
    <div>
      <h1>Mini-SOC</h1>
      <p>{messaggio}</p>
    </div>
  );
}

export default App;