"""Threads ve Instagram anahtarlarini suresi dolmadan yeniler ve GitHub gizli anahtarlarina geri yazar.

Kullanim: python3 scripts/th_yenile.py kontrol|yenile
  kontrol: hicbir sey degistirmez; anahtarlar calisiyor mu, PAT gizli anahtar
           yazma yetkisine sahip mi (public-key okunabiliyor mu) bakar.
  yenile : her anahtari Meta'dan yeniler (60 gun), YENI anahtar calisiyorsa
           gizli anahtara yazar; calismiyorsa eskisine dokunmaz.

Ortam: GH_PAT (yalniz bu depo, Secrets: read and write), GITHUB_REPOSITORY,
       THREADS_TOKEN, THREADS_TOKEN_EN (IG 05.12'de cikarildi).
Guvenlik: anahtar degerleri hicbir zaman yazdirilmaz; yeni anahtar alinir alinmaz
          ::add-mask:: ile gunlukte gizlenir.
Kaynak: developers.facebook.com/docs/threads/get-started/long-lived-tokens
        developers.facebook.com/documentation/instagram-platform/reference/refresh_access_token
        (Instagram: en az 24 saatlik, suresi dolmamis anahtar; yenilenen 60 gun gecerli)
"""
import base64, json, os, sys, urllib.parse, urllib.request

ANAHTARLAR = [("THREADS_TOKEN", "threads"), ("THREADS_TOKEN_EN", "threads")]
# 05.12 aksam (kurucu karari): IG_TOKEN ve IG_TOKEN_EN listeden cikarildi. Meta oturumu
# "guvenlik nedeniyle" gecersiz kildi (code 190); Instagram'a artik API ile gonderi yapilmiyor
# (Reels elle, telefondan). Yeniden gerekirse: anahtarlari Meta panelinde uret, buraya
# ("IG_TOKEN", "ig"), ("IG_TOKEN_EN", "ig") ekle ve is akisindaki env satirlarini geri koy.
API = {
    "threads": dict(me="https://graph.threads.net/v1.0/me", alan="id,username",
                    yenile="https://graph.threads.net/refresh_access_token", tur="th_refresh_token"),
    "ig": dict(me="https://graph.instagram.com/me", alan="user_id,username",
               yenile="https://graph.instagram.com/refresh_access_token", tur="ig_refresh_token"),
}
GH = "https://api.github.com"


def istek(url, yontem="GET", veri=None, pat=None):
    h = {"User-Agent": "mobilcv-th-yenile"}
    if pat:
        h.update({"Authorization": f"Bearer {pat}", "Accept": "application/vnd.github+json",
                  "X-GitHub-Api-Version": "2022-11-28"})
    govde = None
    if veri is not None:
        govde = json.dumps(veri).encode()
        h["Content-Type"] = "application/json"
    r = urllib.request.Request(url, data=govde, headers=h, method=yontem)
    try:
        with urllib.request.urlopen(r, timeout=30) as y:
            ham = y.read()
            return y.status, (json.loads(ham) if ham else {})
    except urllib.error.HTTPError as e:
        try:
            j = json.loads(e.read())
        except Exception:
            j = {}
        return e.code, j


def kim(anahtar, api):
    q = urllib.parse.urlencode({"fields": API[api]["alan"], "access_token": anahtar})
    k, j = istek(f"{API[api]['me']}?{q}")
    if k != 200:
        e = j.get("error", {}) if isinstance(j, dict) else {}
        # Anahtar degeri yazilmaz; yalniz Meta'nin hata kodu ve mesaji.
        print(f"  ayrinti: HTTP {k}, code={e.get('code')}, subcode={e.get('error_subcode')}, "
              f"type={e.get('type')}, mesaj={str(e.get('message', ''))[:200]}")
        return None
    return j.get("username")


def sifrele(acik_anahtar_b64, deger):
    from nacl import encoding, public
    a = public.PublicKey(acik_anahtar_b64.encode(), encoding.Base64Encoder())
    return base64.b64encode(public.SealedBox(a).encrypt(deger.encode())).decode()


def main():
    islem = (sys.argv[1] if len(sys.argv) > 1 else "kontrol").strip()
    if islem not in ("kontrol", "yenile"):
        sys.exit(f"bilinmeyen islem: {islem}")
    pat, depo = os.environ.get("GH_PAT", ""), os.environ["GITHUB_REPOSITORY"]
    hata = 0

    if not pat:
        print("HATA: GH_PAT gizli anahtari yok (kurucu eklemeli).")
        sys.exit(1)
    k, pk = istek(f"{GH}/repos/{depo}/actions/secrets/public-key", pat=pat)
    if k != 200:
        print(f"HATA: PAT ile gizli anahtar acik anahtari okunamadi (HTTP {k}). "
              "PAT bu depoya ve 'Secrets: Read and write' yetkisine sahip olmali ya da suresi dolmus olabilir.")
        sys.exit(1)
    print("PAT: gizli anahtar yetkisi var.")

    for ad, api in ANAHTARLAR:
        eski = os.environ.get(ad, "")
        if not eski:
            print(f"{ad}: BOS – atlandi."); hata += 1; continue
        kullanici = kim(eski, api)
        if not kullanici:
            print(f"{ad}: mevcut anahtar CALISMIYOR (suresi dolmus olabilir; elle yeniden uretilmeli)."); hata += 1; continue
        if islem == "kontrol":
            print(f"{ad}: calisiyor (@{kullanici})."); continue

        q = urllib.parse.urlencode({"grant_type": API[api]["tur"], "access_token": eski})
        k, j = istek(f"{API[api]['yenile']}?{q}")
        yeni = j.get("access_token") if k == 200 else None
        if not yeni:
            hata_ozet = (j.get("error") or {}).get("message", "")[:120]
            print(f"{ad}: yenileme BASARISIZ (HTTP {k}) {hata_ozet} – eski anahtar yerinde."); hata += 1; continue
        print(f"::add-mask::{yeni}")
        if kim(yeni, api) != kullanici:
            print(f"{ad}: yeni anahtar dogrulanamadi – gizli anahtar DEGISTIRILMEDI."); hata += 1; continue
        k, _ = istek(f"{GH}/repos/{depo}/actions/secrets/{ad}", "PUT",
                     {"encrypted_value": sifrele(pk["key"], yeni), "key_id": pk["key_id"]}, pat=pat)
        if k in (201, 204):
            gun = int(j.get("expires_in", 0)) // 86400
            print(f"{ad}: yenilendi ve kaydedildi (@{kullanici}, yaklasik {gun} gun gecerli).")
        else:
            print(f"{ad}: gizli anahtar yazilamadi (HTTP {k}) – eski anahtar yerinde."); hata += 1

    sys.exit(1 if hata else 0)


if __name__ == "__main__":
    main()
