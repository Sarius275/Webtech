import streamlit as st
from loguru import logger

def show_about_page():
    """Zeigt die About-Seite mit Projekt- und Lizenzinformationen"""
    st.title("🏛️ Über Theogony")

    # Lizenz und Attribution
    st.markdown("""
    ## 📄 Lizenzen und Attributionen
    
    ### Verwendete Icons und Emojis
    Alle in dieser Anwendung verwendeten Emojis stammen aus dem **Unicode Standard** und sind 
    gemeinfrei (Public Domain). Sie unterliegen keinen Urheberrechtsbeschränkungen:
    
    - 🏛️ **Classical Building** (U+1F3DB) - Hauptsymbol der Anwendung
    - ⚡ **High Voltage** (U+26A1) - Symbol für Götter-Kräfte
    - 💬 **Speech Balloon** (U+1F4AC) - Chat-Symbol
    - 📊 **Bar Chart** (U+1F4CA) - Statistiken-Symbol
    - 🏗️ **Building Construction** (U+1F3D7) - Erstellung-Symbol
    - 📚 **Books** (U+1F4DA) - Wissen-Symbol
    - 👥 **Busts in Silhouette** (U+1F465) - Benutzer-Symbol
    - 🎯 **Direct Hit** (U+1F3AF) - Ziel-Symbol
    - 🔧 **Wrench** (U+1F527) - Technik-Symbol
    
    **Quelle**: Unicode Consortium  
    **Lizenz**: Public Domain / Unicode License  
    **Website**: https://unicode.org/emoji/
    
    ### Externe APIs und Dienste
    
    #### Wikipedia API
    - **Dienst**: Wikimedia Foundation REST API
    - **Lizenz**: Creative Commons Attribution-ShareAlike 3.0 Unported (CC BY-SA 3.0)
    - **Website**: https://www.mediawiki.org/wiki/API:Main_page
    - **Nutzung**: Abruf von Artikelinhalten zur Götter-Charakterisierung
    
    #### DBpedia
    - **Dienst**: DBpedia SPARQL Endpoint
    - **Lizenz**: Creative Commons Attribution-ShareAlike 3.0 Unported (CC BY-SA 3.0)
    - **Website**: https://wiki.dbpedia.org/
    - **Nutzung**: Strukturierte Daten über mythologische Entitäten
    """)

def main():
    st.set_page_config(
        page_title="🏛️ Über Theogony",
        page_icon="🏛️",
        layout="wide"
    )

    show_about_page()

if __name__ == "__main__":
    main()
