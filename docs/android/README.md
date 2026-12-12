# Sofyana on Android

The Android app is a **Trusted Web Activity (TWA)**: a small native shell from the Play Store that opens
https://sofyana.app full screen, with no browser bar. Same code, same accounts, same progress as the website;
every web deploy updates the app at once. No second codebase to keep in step.

What the website already provides (quiz/pwa.py):

| URL | Purpose |
|-----|---------|
| `/manifest.webmanifest` | name, icons, colours, start page (`/?source=app`), Games / Progress shortcuts |
| `/sw.js` | service worker: caches static files, shows `/offline/` without internet. Never caches pages (they hold a child's data) |
| `/.well-known/assetlinks.json` | proves to Android that the app may open the site full screen |

## 1. Build the app (one time, on any computer with Node)

```sh
npm i -g @bubblewrap/cli
mkdir sofyana-android && cd sofyana-android
cp <repo>/docs/android/twa-manifest.json .
bubblewrap init --manifest https://sofyana.app/manifest.webmanifest   # accept the values; it offers to install a JDK and the Android SDK
bubblewrap build                                                   # → app-release-bundle.aab (+ app-release-signed.apk to sideload)
```

`bubblewrap init` creates the upload key `sofyana-upload.keystore`. **Back it up and keep its passwords
safe** (password manager): losing it means you cannot update the app.

Test on a phone first: `adb install app-release-signed.apk` (or copy the .apk to the phone).
Until step 3 is done the app shows a browser bar at the top: that is expected.

## 2. Publish on Google Play

1. Play Console → create app "Sofyana" (free, Education).
2. Upload `app-release-bundle.aab` to Internal testing first, then Production.
3. Target audience includes children under 13 → the app falls under the **Families policy**: privacy policy URL
   (https://sofyana.app/confidentialite/), no ads, no third-party SDKs (Sofyana loads none, see
   quiz/test_no_third_party.py), content rating questionnaire, Data safety form (account data, answers, no sharing).

## 3. Remove the browser bar (Digital Asset Links)

Play Console → Test and release → App integrity → App signing: copy the **SHA-256 certificate fingerprint**
of the app signing key (and of the upload key, to also trust the sideloaded APK). On the server:

```sh
# /etc/systemd/system/sofyana.service.d/android.conf  (or wherever the service env lives)
[Service]
Environment=SOFYANA_ANDROID_PACKAGE=app.sofyana.twa
Environment=SOFYANA_ANDROID_SHA256=AA:BB:...:FF,11:22:...:99
```

then `systemctl daemon-reload && systemctl restart sofyana` and check
`curl https://sofyana.app/.well-known/assetlinks.json`. Reopen the app: the bar is gone.

## Updating the app

Website changes need nothing. Rebuild the shell only to change its name, icon, package or Android settings:
bump `appVersionCode` in twa-manifest.json, `bubblewrap update && bubblewrap build`, upload the new .aab.

## Later

- Push notifications (homework reminders, competition starts): `enableNotifications` + Web Push.
- iOS: the same manifest makes Sofyana installable from Safari ("Add to Home Screen"); an App Store shell
  (Capacitor) can come later if needed.
