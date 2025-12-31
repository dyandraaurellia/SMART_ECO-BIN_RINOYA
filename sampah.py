import streamlit as st
import pandas as pd
import joblib
import serial
import time

# ================= KONFIGURASI =================
COM_PORT = 'COM5'  # Sudah benar
BAUD_RATE = 115200

# ================= LOAD MODEL =================
try:
    model = joblib.load('smart_trash_model.pkl')
except FileNotFoundError:
    st.error("File 'smart_trash_model.pkl' tidak ditemukan!")
    st.stop()

# ================= SETUP TAMPILAN =================
st.set_page_config(page_title="Smart Eco-Bin Monitor", page_icon="🗑", layout="wide")

st.title("🗑 Smart Eco-Bin: AI Waste Monitoring")
st.markdown("Sistem deteksi kapasitas dan bau sampah berbasis IoT & Machine Learning")

col1, col2, col3 = st.columns(3)
box_jarak = col1.metric("Jarak Sampah (cm)", "0 cm")
box_gas = col2.metric("Kadar Gas (ppm)", "0")
box_status = col3.empty()

st.subheader("Grafik Real-time")
chart_holder = st.empty()
data_history = pd.DataFrame(columns=['Gas', 'Jarak'])

start_btn = st.button("MULAI MONITORING")

if start_btn:
    try:
        # Coba buka serial
        st.info(f"Mencoba koneksi ke {COM_PORT}...")
        ser = serial.Serial(COM_PORT, BAUD_RATE, timeout=2)
        time.sleep(3)  # Tunggu ESP32 reset
        
        # Bersihkan buffer (kadang ada data lama)
        ser.flushInput()
        
        st.success(f"✅ Terhubung ke {COM_PORT}!")
        box_status.info("Menunggu data sensor...")

        while True:
            # Baca data
            if ser.in_waiting > 0:
                line = ser.readline().decode('utf-8', errors='ignore').strip()
                
                # Debug: Tampilkan data mentah
                st.write(f"Data mentah: {line}")  # HAPUS INI SETELAH BERHASIL
                
                if line and ',' in line:
                    try:
                        parts = line.split(',')
                        dist = float(parts[0])
                        gas = int(parts[1])
                        
                        # === PREDIKSI AI ===
                        prediksi = model.predict([[dist, gas]])[0]
                        
                        # Tampilkan
                        box_jarak.metric("Jarak Sampah (cm)", f"{dist:.1f}")
                        box_gas.metric("Kadar Gas", f"{gas}")
                        
                        # === LOGIKA KONTROL TAMBAHAN ===
                        led_active = False
                        buzzer_active = False
                        
                        # Cek jarak untuk LED (0-4 cm = penuh)
                        if 0 <= dist <= 4:
                            led_active = True
                        
                        # Cek gas untuk buzzer sirene (≥2500 ppm)
                        if gas >= 2500:
                            buzzer_active = True
                        
                        # === LOGIKA PRIORITAS STATUS ===
                        # Cek kondisi berbahaya: Penuh DAN Bau
                        if led_active and buzzer_active:
                            box_status.error(f"🚨 STATUS: PENUH & BAU BUSUK!")
                            ser.write(b'4')  # LED + Buzzer keduanya
                        
                        # Prioritas berikutnya: Bau Busuk (dari prediksi AI atau sensor)
                        elif prediksi == "Bau_Busuk" or buzzer_active:
                            box_status.error(f"⚠ STATUS: Bau_Busuk")
                            ser.write(b'3')  # Buzzer sirene
                        
                        # Prioritas selanjutnya: Penuh (dari prediksi AI atau sensor)
                        elif prediksi == "Penuh" or led_active:
                            box_status.warning(f"⚠ STATUS: Penuh")
                            ser.write(b'2')  # LED nyala
                        
                        # Status Normal
                        else:
                            box_status.success(f"✅ STATUS: {prediksi}")
                            ser.write(b'0')  # Semua mati

                        # Update Grafik
                        new_data = pd.DataFrame({'Gas': [gas], 'Jarak': [dist]})
                        data_history = pd.concat([data_history, new_data], ignore_index=True).tail(50)
                        chart_holder.line_chart(data_history)
                        
                    except (ValueError, IndexError) as e:
                        st.warning(f"Error parsing: {line} | {e}")
                        pass

            time.sleep(0.1)  # Jeda kecil biar CPU tidak overload

    except serial.SerialException as e:
        st.error(f"❌ Gagal membuka {COM_PORT}!")
        st.error(f"Detail error: {e}")
        st.info("Cek: Serial Monitor ditutup? Port benar? Driver terinstall?")

    except KeyboardInterrupt:
        st.info("Monitoring dihentikan")
        ser.close()