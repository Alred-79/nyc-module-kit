# Testing on a real phone

GPS, the camera and the microphone only work on **https** pages, so `npm run dev:phone` serves the app over https on your network with a self-signed certificate.

## Set up (about 5 minutes)

1. Put the laptop and the phone on the **same Wi-Fi**. Campus and guest networks sometimes block devices from seeing each other; a phone hotspot works if that happens.
2. Start the backend from `modules/enroute-waypoint`. Either:
   - real AI: `uvicorn backend.main:app --host 127.0.0.1 --port 8000`, with the AWS settings in `.env`; or
   - no keys: `python3 frontend/dev/stand_in_backend.py`
3. Start the app from `modules/enroute-waypoint/frontend`:
   ```bash
   VITE_API_MODE=live npm run dev:phone
   ```
   Leave out `VITE_API_MODE=live` to test with simulated data and no backend.
4. On the phone, open the **Network** address that Vite prints, such as `https://192.168.1.23:5173`.
5. Accept the certificate warning. It appears because the certificate is self-made, and that's expected on your own network.
   - iPhone (Safari): **Show Details**, then **visit this website**, then **Visit Website**.
   - Android (Chrome): **Advanced**, then **Proceed to … (unsafe)**.

## Checklist

Tick each one and note the phone model and browser.

| # | Check | How | Expected |
|---|---|---|---|
| 1 | Page loads | Open the address | Map, trip bar and tabs, with nothing cut off. The Subway tab fits on the screen |
| 2 | GPS permission | ⚙, then **📍 My GPS** | One permission prompt. After you allow it: a blue dot and "accurate to about N m" |
| 3 | GPS refused | Refuse the prompt, then tap My GPS again | No second prompt. The app says location is off and uses the simulated walk |
| 4 | Route from GPS | With GPS on, pick a destination | The route starts at the blue dot |
| 5 | Camera (See) | See tab, then **📷 Take a photo** | The back camera opens. After the shot: a preview, "N faces were blurred" if anyone is in it, and an answer or "follow the map" |
| 6 | Faces blurred | Photograph a friend who agrees to it | The preview shows the face pixelated. That preview is exactly what was sent |
| 7 | Camera (report) | Subway, then **Report elevator**, then **📷 Photograph the elevator sign** | The camera opens. Faces are blurred, and a draft appears to check |
| 8 | Microphone | Ask tab, then 🎤 | One microphone prompt. What you say appears in the box and is not sent until you tap Ask. On Firefox there's no 🎤 button; use the keyboard's own dictation |
| 9 | Discover while walking | Turn Discover on and walk about 200 m | At most one small notice, no sooner than 2 minutes after the last |
| 10 | Step-free trip | Subway, then **Step-free trip**, then save one | Leave-by time and legs. A new plan, if any, waits for Accept or Refuse |
| 11 | Offline | Turn on airplane mode | The "You're offline" notice appears, and the route stays on screen |
| 12 | Add to home screen | Browser menu, then **Add to Home Screen** | It opens full screen with the Waypoint icon |
| 13 | Dark mode | Switch the phone to dark mode | Everything is readable |

## If something fails

- **No camera or GPS prompt:** the page isn't on https. Check that the address starts with `https://`.
- **"Couldn't check this photo for faces, so it wasn't sent":** the face detector didn't load, often on very old phones or a slow network. Try again. The photo is deliberately not sent without the check.
- **"Can't reach the Waypoint server":** the backend isn't running, or not on port 8000. The phone talks to the laptop's Vite server, which forwards to the backend.
- **The map is blank:** the phone can't reach the map tiles. Everything else still works, and the route also shows as text.
