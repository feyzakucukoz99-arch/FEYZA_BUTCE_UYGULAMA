import streamlit as st
import pandas as pd
import pyttsx3
import speech_recognition as sr
import os
import threading

tts_engine = pyttsx3.init()

def speak(text):
    st.components.v1.html(f"""
    <script>
    var msg = new SpeechSynthesisUtterance("{text}");
    window.speechSynthesis.speak(msg);
    </script>
    """, height=0)

def listen_background(callback):
    def _run():
        recognizer = sr.Recognizer()
        with sr.Microphone() as source:
            print("Dinleniyor...")
            audio = recognizer.listen(source)
        try:
            komut = recognizer.recognize_google(audio, language="tr-TR")
            print(f"Algılanan Komut: {komut}")
            callback(komut.lower())
        except:
            print("Komut algılanamadı.")
    threading.Thread(target=_run).start()

EXCEL_PATH = "BÜTÇE ÇALIŞMAA.xlsx"

st.set_page_config(page_title="Bütçe Uygulaması", page_icon="💼", layout="wide")

if "df" not in st.session_state:
    df = pd.read_excel(EXCEL_PATH)
    df["CurrentSalary"] = pd.to_numeric(df["CurrentSalary"], errors="coerce")
    df["NewSalary"] = pd.to_numeric(df["NewSalary"], errors="coerce")
    df["BÜTÇE DIŞI TALEPLER İLE"] = pd.to_numeric(df["BÜTÇE DIŞI TALEPLER İLE"], errors="coerce")
    df["PersonRef"] = pd.to_numeric(df["PersonRef"], errors="coerce")
    st.session_state.df = df

def hesapla():
    st.session_state.df["KULLANILAN BÜTÇE DIŞI DAHİL"] = st.session_state.df["CurrentSalary"] * 1.4
    st.session_state.df["SİSTEM KALAN"] = st.session_state.df["KULLANILAN BÜTÇE DIŞI DAHİL"] - st.session_state.df["NewSalary"]
    st.session_state.df["BÜTÇE DIŞI KALAN"] = st.session_state.df["KULLANILAN BÜTÇE DIŞI DAHİL"] - st.session_state.df["BÜTÇE DIŞI TALEPLER İLE"]

hesapla()
df = st.session_state.df

with st.sidebar:
    butce_yoneticisi = st.selectbox("Bütçe Düşüşü Yapılacak Yönetici", sorted(pd.concat([df["1.YÖNETİCİSİ"], df["2.YÖNETİCİSİ"], df["3.YÖNETİCİSİ"], df["4.YÖNETİCİSİ"]).dropna().unique()))
    manuel_ref = st.text_input("Manuel PersonRef Girişi")

df_filtered = df[(df["1.YÖNETİCİSİ"] == butce_yoneticisi) |
                 (df["2.YÖNETİCİSİ"] == butce_yoneticisi) |
                 (df["3.YÖNETİCİSİ"] == butce_yoneticisi) |
                 (df["4.YÖNETİCİSİ"] == butce_yoneticisi)]

# Yalnızca manuel girilen ref ile işlem yapılacak
if manuel_ref:
    try:
        manuel_ref = int(manuel_ref)
        secilen_kisi = manuel_ref
    except:
        st.warning("Lütfen geçerli bir PersonRef giriniz.")
        secilen_kisi = None
else:
    secilen_kisi = None

# Filtrelemede sadece yöneticinin bütçesi gösterilecek
df_filtered_for_display = df_filtered.copy()

st.title("💼 Bütçe Uygulaması")

st.metric("KULLANILAN BÜTÇE DIŞI DAHİL", f"{df_filtered_for_display['CurrentSalary'].sum() * 1.4:,.2f} TL")
st.metric("SİSTEM KALAN", f"{df_filtered_for_display['KULLANILAN BÜTÇE DIŞI DAHİL'].sum() - df_filtered_for_display['NewSalary'].sum():,.2f} TL")
st.metric("BÜTÇE DIŞI KALAN", f"{df_filtered_for_display['KULLANILAN BÜTÇE DIŞI DAHİL'].sum() - df_filtered_for_display['BÜTÇE DIŞI TALEPLER İLE'].sum():,.2f} TL")

# PersonRef görünürlüğünü kaldırdık
st.dataframe(df_filtered_for_display[["CurrentSalary", "NewSalary", "BÜTÇE DIŞI TALEPLER İLE", "KULLANILAN BÜTÇE DIŞI DAHİL", "SİSTEM KALAN", "BÜTÇE DIŞI KALAN"]])

tutar = st.number_input("Tutar (TL)", step=100.0)
islem = st.radio("İşlem Türü", ["Bütçeden Düş (Sistem Kalan)", "Bütçeye Ekle (Sistem Kalan)", "Bütçeden Düş (Bütçe Dışı Kalan)", "Bütçeye Ekle (Bütçe Dışı Kalan)"])

def islem_yap(person_ref, tutar, islem_tipi):
    kisi_satir = df[df["PersonRef"] == person_ref]

    if kisi_satir.empty:
        st.warning("Girilen PersonRef ile eşleşen kişi bulunamadı.")
        return

    index = kisi_satir.index[0]
    if islem_tipi == "Bütçeden Düş (Sistem Kalan)":
        st.session_state.df.at[index, "NewSalary"] += tutar
    elif islem_tipi == "Bütçeye Ekle (Sistem Kalan)":
        st.session_state.df.at[index, "NewSalary"] -= tutar
    elif islem_tipi == "Bütçeden Düş (Bütçe Dışı Kalan)":
        st.session_state.df.at[index, "BÜTÇE DIŞI TALEPLER İLE"] += tutar
    elif islem_tipi == "Bütçeye Ekle (Bütçe Dışı Kalan)":
        st.session_state.df.at[index, "BÜTÇE DIŞI TALEPLER İLE"] -= tutar
    hesapla()
    st.rerun()

if st.button("İşlem Yap"):
    if secilen_kisi is not None:
        islem_yap(secilen_kisi, tutar, islem)

if st.button("Kaydet"):
    st.session_state.df.to_excel(EXCEL_PATH, index=False)
    st.success("Veriler kaydedildi.")
    speak("Veriler kaydedildi.")

if st.button("Sesli Komut Dinle"):
    def komut_yorumla(komut):
        if "dış" in komut:
            islem_yap(secilen_kisi, tutar, "Bütçeden Düş (Bütçe Dışı Kalan)")
            speak(f"{tutar} TL bütçe dışı kalandan düşüldü.")
        elif "düş" in komut:
            islem_yap(secilen_kisi, tutar, "Bütçeden Düş (Sistem Kalan)")
            speak(f"{tutar} TL sistem kalandan düşüldü.")
        elif "ekle" in komut:
            islem_yap(secilen_kisi, tutar, "Bütçeye Ekle (Sistem Kalan)")
            speak(f"{tutar} TL sistem kalana eklendi.")
        elif "kaydet" in komut:
            st.session_state.df.to_excel(EXCEL_PATH, index=False)
            speak("Veriler kaydedildi.")
        st.rerun()

    listen_background(komut_yorumla)
