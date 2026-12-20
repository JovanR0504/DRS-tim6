import { io } from 'socket.io-client'
import { API_URL } from '../config.js'
import { getToken } from './client.js'

// WebSocket veza sa Engine-om. Pri prekidu se sama ponovo povezuje.
// Ko je napravi, mora i da je zatvori: socket.disconnect() kada stranica nestane.
export function createSocket() {
  return io(API_URL, {
    // Funkcija, a ne gotov objekat: pri svakom povezivanju šalje se trenutni token.
    auth: (send) => send({ token: getToken() }),
  })
}
