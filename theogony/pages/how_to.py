"""
How-to-Use Seite.

Warum/Wofür: Anleitung für Nutzer, getrennt von der Hauptlogik.
"""
import streamlit as st
from theogony.config import MYTHOLOGIES

st.set_page_config(page_title="📖 Theogony Anleitung", page_icon="📖")

def show_how_to_use() -> None:
    """Rendern der How-to-Use Anleitung."""
    st.title("❓ Theogony Anleitung")
    st.write("Willkommen bei Theogony! Diese Anleitung hilft Ihnen, das Beste aus der Anwendung herauszuholen.")

    tab_gods, tab_chat, tab_tips, tab_features, tab_mythologies = st.tabs(
        ["🏛️ Götter erstellen", "💬 Chat", "🎯 Tipps", "🔧 Funktionen", "🌍 Mythologien"]
    )

    # ---------- Götter erstellen ----------
    with tab_gods:
        st.subheader("⚡ Götter erstellen")
        st.write("Schritt-für-Schritt Anleitung:")
        st.markdown(
            """
            1. **Mythologie wählen**  
               - Wählen Sie eine aus 6 verschiedenen Mythologien  
               - Jede Mythologie hat eigene Charakteristika und Beispiele  
            2. **Grundinformationen eingeben**  
               - **Name**: Einprägsamer Name  
               - **Domäne**: Wofür ist Ihr Gott zuständig?  
               - **Beschreibung**: Optional, aber empfohlen  
            3. **Detaillierte Eigenschaften**  
               - **Persönlichkeit**: Verhalten und Charakter  
               - **Aussehen**: Besondere Merkmale  
               - **Kräfte**: Besondere Fähigkeiten  
               - **Hintergrundgeschichte**: Herkunft Ihres Gottes  
            """
        )
        with st.expander("💡 Kreativitäts-Tipps"):
            st.write("- Einzigartige Domänen wählen")
            st.write("- Komplexe Persönlichkeiten mit Widersprüchen")
            st.write("- Moderne Elemente einbauen")
            st.write("- Schwächen und Grenzen berücksichtigen")

    # ---------- Chat ----------
    with tab_chat:
        st.subheader("💬 Chat mit Göttern")
        st.markdown(
            """
            1. **Gott auswählen**: Sehen Sie Eigenschaften in der Seitenleiste  
            2. **Chat erstellen oder auswählen**: Eigene Historie pro Chat  
            3. **Unterhaltung führen**: KI antwortet basierend auf Persönlichkeit  
            """
        )
        with st.expander("🗣️ Chat-Tipps"):
            st.write("- Direkte Ansprache des Gottes")
            st.write("- Offene Fragen stellen")
            st.write("- Rollenspiel nutzen")
            st.write("- Geduld bei komplexen Antworten")

    # ---------- Tipps ----------
    with tab_tips:
        st.subheader("🎯 Tipps für beste Ergebnisse")
        col1, col2 = st.columns(2)
        with col1:
            st.write("**✅ Do's:**")
            st.write("- Detaillierte Götterbeschreibungen erstellen")
            st.write("- Spezifische Fragen stellen")
            st.write("- Mythologischen Kontext respektieren")
            st.write("- Geduldig auf Antworten warten")
        with col2:
            st.write("**❌ Don'ts:**")
            st.write("- Zu kurze oder unspezifische Beschreibungen")
            st.write("- Unhöfliche Nachrichten")
            st.write("- Viele Chats gleichzeitig führen")
            st.write("- Persönlichkeit des Gottes ignorieren")

    # ---------- Funktionen ----------
    with tab_features:
        st.subheader("🔧 Verfügbare Funktionen")
        st.write("### Navigation:")
        st.write("- 🏠 Startseite: Überblick und Schnellzugriff")
        st.write("- ⚡ Meine Götter: Götter erstellen und verwalten")
        st.write("- 💬 Chat: Kommunikation mit Göttern")
        st.write("- ❓ How-to-Use: Diese Anleitung")
        st.write("- 👤 Account: Kontoverwaltung")
        st.write("### Götter-Management:")
        st.write("- Erstellen, Anzeigen, Bearbeiten, Löschen")
        st.write("- KI-Verbesserung möglich")
        st.write("### Chat-Features:")
        st.write("- Multiple Chats pro Gott")
        st.write("- Historie wird gespeichert")
        st.write("- KI-generierte Antworten in Echtzeit")

    with tab_mythologies:
        st.subheader("🌍 Verfügbare Mythologien")
        st.write("Jede Mythologie bietet einzigartige Götter und Charakteristika:")

        for mythology_key, details in MYTHOLOGIES.items():
            with st.expander(f"{details['flag']} {details['name']}"):
                st.write(f"**Beschreibung:** {details['description']}")


# Hauptfunktion
if __name__ == "__main__":
    show_how_to_use()
else:
    show_how_to_use()
