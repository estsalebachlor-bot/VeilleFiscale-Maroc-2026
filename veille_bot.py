import os
import smtplib
import urllib.request
import xml.etree.ElementTree as ET
from email.mime.text import MIMEText
from datetime import datetime

# 1. Les mots-clés li bghiti t-raqeb
MOTS_CLES = ["impôt", "taxe", "fraude fiscale", "loi de finances", "tva", "is", "ir", "cgi", "dgi", "cnss"]

# 2. Les sources officielles & presse (Flux RSS)
# *Mola7ada: SGG w DGI ma-3ndhomch RSS m-hlloul dima, walakin had l-script kay-hawl m3ahom + Google News Officiel "site:tax.gov.ma" w "site:sgg.gov.ma" (hadi ahsan tariqa f l-3alam bach t-jib l-officiel 100%!)
SOURCES = {
    "DGI Officiel (tax.gov.ma)": "https://news.google.com/rss/search?q=site:tax.gov.ma&hl=fr&gl=MA&ceid=MA:fr",
    "SGG Officiel (sgg.gov.ma)": "https://news.google.com/rss/search?q=site:sgg.gov.ma&hl=fr&gl=MA&ceid=MA:fr",
    "Ministère Finances (finances.gov.ma)": "https://news.google.com/rss/search?q=site:finances.gov.ma&hl=fr&gl=MA&ceid=MA:fr",
    "Medias24": "https://www.medias24.com/feed/",
    "L'Economiste": "https://www.leconomiste.com/rss.xml",
}

def fetch_alerts():
    alertes = []
    headers = {'User-Agent': 'Mozilla/5.0'}
    for source_name, url in SOURCES.items():
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=15) as resp:
                xml_data = resp.read()
            root = ET.fromstring(xml_data)
            for item in root.findall('.//item')[:10]:
                title = item.findtext('title', '')
                link = item.findtext('link', '')
                pub_date = item.findtext('pubDate', '')
                text_check = title.lower()
                matched = [kw for kw in MOTS_CLES if kw in text_check]
                if matched:
                    alertes.append({
                        "source": source_name,
                        "title": title,
                        "link": link,
                        "date": pub_date,
                        "keywords": ", ".join(matched)
                    })
        except Exception as e:
            print(f"Erreur sur {source_name}: {e}")
    return alertes

def send_email(alertes):
    email_user = os.environ.get("EMAIL_USER")
    email_pass = os.environ.get("EMAIL_PASS")
    if not email_user or not email_pass:
        print("EMAIL_USER ou EMAIL_PASS manquant.")
        return

    today = datetime.now().strftime("%d/%m/%Y %H:%M")
    html = f"<h2>Bulletin VeilleFiscale Maroc — {today}</h2>"
    html += f"<p><strong>{len(alertes)}</strong> nouvelle(s) alerte(s) détectée(s) sur les sources officielles :</p><ul>"
    for a in alertes:
        html += (
            f"<li style='margin-bottom:10px;'>"
            f"<strong>[{a['source']}]</strong> <a href='{a['link']}'>{a['title']}</a><br/>"
            f"<span style='color:#D97706;'>Mots-clés : {a['keywords']}</span> | <small>{a['date']}</small>"
            f"</li>"
        )
    html += "</ul>"

    msg = MIMEText(html, "html", "utf-8")
    msg["Subject"] = f"[VeilleFiscale MA] {len(alertes)} Alertes Officielles ({today})"
    msg["From"] = email_user
    msg["To"] = email_user

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(email_user, email_pass)
        server.send_message(msg)
    print("Email envoyé avec succès !")

if __name__ == "__main__":
    results = fetch_alerts()
    if results:
        send_email(results)
    else:
        print("Aucune nouvelle alerte correspondant aux mots-clés.")
