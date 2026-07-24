import sqlite3
import re
import streamlit as st

st.set_page_config(page_title="Magic Inventory Dashboard", layout="wide")

def get_db_connection():
    return sqlite3.connect("mtg_database.db")

st.title("🧙‍♂️ Master Magic Inventory Dashboard")
st.write("Manage your inventory by pasting a TCGplayer or Scryfall link, setting your price, and logging it instantly.")

# --- INVENTORY INPUT FORM ---
with st.form("inventory_form"):
    st.subheader("Add New Inventory Item")
    
    url_input = st.text_input("Paste TCGplayer or Scryfall URL:")
    quantity = st.number_input("Quantity", min_value=1, value=1)
    acquired_price = st.number_input("Acquired Price (per item)", min_value=0.0, value=0.0, format="%.2f")
    location = st.text_input("Storage Location (e.g., Binder 1, Bulk Box)")
    condition = st.selectbox("Condition", ["Near Mint", "Lightly Played", "Moderately Played", "Heavily Played", "Damaged"])
    
    submit_button = st.form_submit_button("Add to Inventory")

if submit_button:
    if not url_input.strip():
        st.error("Please enter a valid URL.")
    else:
        conn = get_db_connection()
        cursor = conn.cursor()
        selected_printing_id = None

        # Parse Scryfall URL
        if "scryfall.com" in url_input:
            match = re.search(r'scryfall\.com/card/([^/]+)/([^/]+)', url_input)
            if match:
                set_code, collector_number = match.group(1), match.group(2)
                cursor.execute("""
                    SELECT p.printing_id, c.name, p.set_code, p.rarity 
                    FROM printing p
                    JOIN card c ON p.card_id = c.card_id
                    WHERE LOWER(p.set_code) = LOWER(?) AND p.collector_number = ?
                """, (set_code, collector_number))
                row = cursor.fetchone()
                if row:
                    selected_printing_id = row[0]
                    st.success(f"Matched: {row[1]} ({row[2].upper()})")
                else:
                    st.error("Could not find this specific printing in your database.")
            else:
                st.error("Could not parse the Scryfall URL format.")

        # Parse TCGplayer URL / General Lookup fallback
        elif "tcgplayer.com" in url_input:
            # Fallback text input prompt if it's a TCG link
            card_name_query = st.text_input("Enter card name to match TCG link:")
            if card_name_query:
                cursor.execute("""
                    SELECT p.printing_id, c.name, p.set_code, p.rarity 
                    FROM printing p
                    JOIN card c ON p.card_id = c.card_id
                    WHERE c.name LIKE ?
                    LIMIT 5;
                """, (f"%{card_name_query}%",))
                matches = cursor.fetchall()
                if matches:
                    selected_printing_id = matches[0][0] # Auto-select first match for dashboard ease

        if selected_printing_id:
            cursor.execute("""
                INSERT INTO holding (printing_id, quantity, condition, acquired_price, location)
                VALUES (?, ?, ?, ?, ?)
            """, (selected_printing_id, quantity, condition, acquired_price, location))
            conn.commit()
            st.success("Successfully added item to your inventory database!")

        conn.close()

# --- LIVE INVENTORY VIEW ---
st.divider()
st.subheader("Current Inventory Holdings")

conn = get_db_connection()
try:
    cursor = conn.cursor()
    cursor.execute("""
        SELECT h.holding_id, v.card_name, v.set_code, h.quantity, h.condition, h.acquired_price, h.location 
        FROM holding h
        JOIN v_card_printings v ON h.printing_id = v.printing_id
    """)
    rows = cursor.fetchall()
    if rows:
        st.dataframe(rows, use_container_width=True)
    else:
        st.info("Your inventory is currently empty. Add items above!")
except Exception as e:
    st.info("Inventory table is ready for items.")
conn.close()