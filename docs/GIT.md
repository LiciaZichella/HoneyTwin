# Git in HoneyTwin

Sempre dalla cartella `honeytwin`. Cambia solo le parti tra `< >`.

## 1. Inizio un compito
```powershell
git switch main
git pull
git switch -c <nome>/<compito>          # es. nicola/lettore
```

## 2. Salvo il lavoro (anche più volte al giorno)
```powershell
git add -A
git commit -m "<cosa ho fatto>"         # es. "Lettore: valida l'uscita con lo schema"
git push                                # la prima volta Git ti suggerisce il comando completo: copialo
```

## 3. Ho finito: chiedo di unire
```powershell
git pull origin main                    # prendo le novità degli altri
cd scudo; pytest; cd ..                 # niente test rossi
git push
```
Poi su GitHub: **Compare & pull request** → compila il modello → scegli chi rivede.
Se ti chiedono correzioni: correggi e ripeti il punto 2, la pull request si aggiorna da sola.

## 4. La mia pull request è stata unita
```powershell
git switch main
git pull
```

## Mai
- lavorare direttamente su `main`
- `git push --force`
- mettere nel commit `.env`, password o file della cartella `dati/`

Se qualcosa va storto (conflitto, errore strano): **non provare comandi a caso**, scrivi sul gruppo.

## Solo Licia
- **Unire una pull request**: su GitHub, dopo l'approvazione e con i test verdi → *Merge pull request*.
- **Fine sprint**: `git tag -a v0.2.0 -m "Sprint 1"` e `git push origin v0.2.0`
  (v0.2.0 Sprint 1 · v0.3.0 Sprint 2 · v1.0.0 consegna).
- **Una pull request unita ha rotto tutto**: `git log --oneline`, trova il merge,
  `git revert -m 1 <hash>`, `git push`.