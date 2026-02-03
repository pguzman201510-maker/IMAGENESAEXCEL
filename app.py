import streamlit as st
import pandas as pd
import pytesseract
from PIL import Image, ImageOps
import io
import re

# Set page configuration
st.set_page_config(page_title="Extractor de Números de Imágenes", layout="wide")

st.title("📸 Extractor de Números a Excel")
st.markdown("""
Sube tus capturas de pantalla con columnas de números.
La aplicación extraerá los números en orden y generará un Excel con una sola columna.
""")

# File uploader
uploaded_files = st.file_uploader(
    "Sube tus imágenes aquí (el orden de subida se respeta)",
    type=['png', 'jpg', 'jpeg'],
    accept_multiple_files=True
)

def preprocess_image(image):
    """
    Preprocess the image to improve OCR accuracy for white text on dark background.
    """
    # Resize image to improve OCR accuracy (3x helps with small text/dots)
    width, height = image.size
    new_size = (width * 3, height * 3)
    resized_image = image.resize(new_size, Image.Resampling.LANCZOS)

    # Convert to grayscale
    gray_image = resized_image.convert('L')

    # Invert colors (make it black text on white background)
    inverted_image = ImageOps.invert(gray_image)

    # Apply thresholding (binarization) to sharpen text
    # Slightly higher threshold to catch faint dots
    threshold_image = inverted_image.point(lambda p: 0 if p < 150 else 255)

    return threshold_image

@st.cache_data
def extract_numbers_from_image(image_bytes):
    """
    Extract numbers using Tesseract and filter results.
    """
    # Load image from bytes
    image = Image.open(io.BytesIO(image_bytes))

    # Preprocess
    processed_image = preprocess_image(image)

    # OCR with configuration optimized for blocks of text/numbers
    # --psm 6: Assume a single uniform block of text.
    custom_config = r'--oem 3 --psm 6'
    text = pytesseract.image_to_string(processed_image, config=custom_config)

    # Filter text to find numbers (including decimals)
    numbers = []
    lines = text.split('\n')

    # Regex for finding a number in a line.
    # The user mentioned "only numbers and dots".
    number_pattern = re.compile(r'(\d+[.,]\d+|\d+)')

    for line in lines:
        line = line.strip()
        if not line:
            continue

        # Common OCR fixes
        # Replace commas with dots (common in OCR for 2,5 -> 2.5)
        line = line.replace(',', '.')

        # Find all numbers in the line.
        matches = number_pattern.findall(line)
        for match in matches:
            try:
                # Validate it's a float
                val = float(match)
                numbers.append(val)
            except ValueError:
                continue

    return numbers

if uploaded_files:
    all_numbers = []

    st.divider()
    st.subheader("🔍 Procesando imágenes...")

    progress_bar = st.progress(0)

    for i, uploaded_file in enumerate(uploaded_files):
        # Update progress
        progress_bar.progress((i + 1) / len(uploaded_files))

        # Load image (we need bytes for caching and Image object for display)
        bytes_data = uploaded_file.getvalue()
        image = Image.open(io.BytesIO(bytes_data))

        # Extract (pass bytes to ensure caching works)
        numbers = extract_numbers_from_image(bytes_data)
        all_numbers.extend(numbers)

        # Show small preview of image and extracted count
        with st.expander(f"Imagen {i+1}: {uploaded_file.name} ({len(numbers)} números detectados)", expanded=False):
            col1, col2 = st.columns([1, 2])
            with col1:
                st.image(image, caption="Original", use_column_width=True)
                # We need to re-process here for display since we didn't return the processed image
                st.image(preprocess_image(image), caption="Procesada (OCR)", use_column_width=True)
            with col2:
                st.write(numbers)

    # DataFrame creation
    df = pd.DataFrame(all_numbers, columns=["Numeros"])

    st.divider()
    st.subheader("✅ Resultados Verificados")
    st.write("Puedes editar los números aquí si ves algún error:")

    # Editable dataframe
    edited_df = st.data_editor(df, num_rows="dynamic", height=400)

    # Excel generation
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
        edited_df.to_excel(writer, index=False, sheet_name='Datos')

    st.download_button(
        label="📥 Descargar Excel",
        data=buffer.getvalue(),
        file_name="numeros_extraidos.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

else:
    st.info("Sube una o más imágenes para comenzar.")
