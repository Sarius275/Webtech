# 🏛️ Theogony - Mythologische Götter-Plattform

## Inhaltsverzeichnis

1. [Anwendungskonzept](#anwendungskonzept)
2. [Gesamtarchitektur](#gesamtarchitektur)
   - [Frontend (Streamlit)](#frontend-streamlit)
   - [Backend (FastAPI REST-API)](#backend-fastapi-rest-api)
   - [MCP-Server (FastMCP)](#mcp-server-fastmcp)
   - [Data-Tier (MariaDB)](#data-tier-mariadb)
3. [Technische Komplexität](#technische-komplexität)
4. [Backend-Funktionalität](#backend-funktionalität)
   - [REST-API Dokumentation](#rest-api-dokumentation)
   - [Verwaltete Ressourcen](#verwaltete-ressourcen)
   - [Mehrwert des Backends](#mehrwert-des-backends)
5. [Deployment & Kubernetes](#deployment--kubernetes)
6. [Anforderungsabdeckung](#anforderungsabdeckung)

## Anwendungskonzept

Theogony ist eine innovative Plattform zur Erstellung und Interaktion mit mythologischen Göttern. Benutzer können eigene Gottheiten aus verschiedenen Mythologien erschaffen, deren Eigenschaften, Domänen und Persönlichkeiten definieren und anschließend in natürlichsprachlichen Gesprächen mit diesen interagieren.

### Kernfunktionalitäten:
- **Benutzerregistrierung und -authentifizierung** mit JWT-Token-basierter Sicherheit
- **Götter-Management**: Erstellung, Bearbeitung und Verwaltung mythologischer Götter
- **Intelligente Chat-Funktionalität** mit LLM-Integration für realistische Götter-Persönlichkeiten
- **Wissenserweiterung** durch automatische Integration von Wikipedia- und DBpedia-Daten
- **Multi-User-Umgebung** mit benutzerspezifischen Göttern und Chat-Verläufen

## Gesamtarchitektur

Die Anwendung folgt einer modernen Microservice-Architektur mit klarer Trennung der Verantwortlichkeiten:

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Frontend      │    │   Backend       │    │   MCP-Server    │
│   (Streamlit)   │◄──►│   (FastAPI)     │◄──►│   (FastMCP)     │
│   Port: 8501    │    │   Port: 8000    │    │   Port: 4200    │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                              │                        │
                              ▼                        ▼
                       ┌─────────────────┐    ┌─────────────────┐
                       │   Data-Tier     │    │   External APIs │
                       │   (MariaDB)     │    │   (Wikipedia,   │
                       │   Port: 3306    │    │    DBpedia)     │
                       └─────────────────┘    └─────────────────┘
```

### Frontend (Streamlit)

**Verantwortlichkeiten:**
- Benutzeroberfläche und User Experience
- Session-Management und Authentifizierung
- Echtzeit-Chat-Interface mit Streaming-Unterstützung
- Götter-Erstellungs- und Verwaltungsformulare
- Responsive Design für verschiedene Bildschirmgrößen

**Technische Besonderheiten:**
- Caching-Strategien für optimierte Performance
- Asynchrone API-Kommunikation
- Session-State-Management für Benutzerdaten

### Backend (FastAPI REST-API)

**Verantwortlichkeiten:**
- REST-API-Endpunkte für alle Geschäftslogik
- JWT-basierte Authentifizierung und Autorisierung
- Datenbankoperationen und Datenvalidierung
- Integration mit LLM-Services für Chat-Funktionalität
- MCP-Client für Tool-Integration

**Technische Besonderheiten:**
- FastAPI mit automatischer OpenAPI/Swagger-Dokumentation
- SQLAlchemy ORM mit Repository-Pattern
- Pydantic-Models für Datenvalidierung
- Strukturierte Logging mit Loguru
- CORS-Middleware für Frontend-Integration

### MCP-Server (FastMCP)

**Verantwortlichkeiten:**
- LLM-Tool-Integration für erweiterte Funktionalitäten
- Wikipedia- und DBpedia-API-Integration
- Götter-Management-Tools für LLM-Zugriff
- Chat-Management-Tools für Konversationssteuerung
- Research-Tools für Wissenserweiterung

**Technische Besonderheiten:**
- FastMCP-Framework für standardisierte Tool-Integration
- Asynchrone API-Services
- Strukturierte Tool-Definition mit Pydantic
- Fehlerbehandlung und Logging

### Data-Tier (MariaDB)

**Verantwortlichkeiten:**
- Persistente Datenspeicherung
- Relationale Datenmodellierung
- Transaktionale Sicherheit
- Performance-Optimierung durch Indizierung

**Datenmodell:**
- **Users**: Benutzerkonten und Authentifizierungsdaten
- **Gods**: Götter-Definitionen mit Attributen und Domänen
- **Chats**: Chat-Sessions zwischen Benutzern und Göttern
- **Messages**: Einzelne Nachrichten in Chat-Verläufen

## Technische Komplexität

### Besondere Komplexitätsaspekte:

1. **Microservice-Architektur**: Drei separate Services mit verschiedenen Technologien (Streamlit, FastAPI, FastMCP)

3. **MCP-Protocol**: Implementation des Model Context Protocol für standardisierte LLM-Tool-Integration

4. **Streaming-Chat**: Server-Sent Events (SSE) für Echtzeit-Chat-Streaming zwischen Frontend und Backend

7. **Repository-Pattern**: Saubere Trennung von Geschäftslogik und Datenzugriff

8. **JWT-Security**: Vollständige Token-basierte Authentifizierung mit Autorisierung

## Backend-Funktionalität

### REST-API Dokumentation

Die vollständige API-Dokumentation ist über Swagger UI verfügbar unter:
- https://theogony.edu.k8s.th-luebeck.dev/restapi/docs

Oder aber über Redocly unter:

- https://theogony.edu.k8s.th-luebeck.dev/restapi/redoc

### Verwaltete Ressourcen

#### 1. Authentifizierung (`/restapi/api/v1/auth/`)
- `POST /register` - Benutzerregistrierung mit Validierung
- `POST /login` - JWT-basierte Benutzeranmeldung (OAuth2PasswordRequestForm)

#### 2. Benutzer-Management (`/restapi/api/v1/users/`)
- `GET /me` - Aktueller Benutzer abrufen
- `PUT /me` - Benutzername ändern
- `PUT /me/password` - Passwort ändern (mit aktuellem Passwort-Check)
- `DELETE /me` - Benutzerkonto löschen

#### 3. Götter-Management (`/restapi/api/v1/gods/`)
- `POST /` - Neuen Gott erstellen (mit Ownership-Check)
- `GET /` - Benutzerspezifische Götter abrufen
- `GET /{god_id}` - Einzelnen Gott abrufen (mit Ownership-Validierung)
- `PUT /{god_id}` - Gott bearbeiten (Name, Mythologie, Domäne, Eigenschaften)
- `DELETE /{god_id}` - Gott löschen (mit Ownership-Check)

#### 4. Chat-Management (`/restapi/api/v1/chats/`)
- `POST /` - Neuen Chat mit Gott erstellen
- `GET /` - Alle Benutzer-Chats abrufen
- `GET /{chat_id}` - Spezifischen Chat mit Nachrichten abrufen
- `POST /{chat_id}/messages` - Nachricht in Chat senden
- `GET /{chat_id}/messages` - Chat-Nachrichtenverlauf abrufen
- `DELETE /{chat_id}` - Chat und alle Nachrichten löschen

#### 5. Gott-spezifische Chats (`/restapi//api/v1/chats/gods/`)
- `GET /{god_id}/chats` - Alle Chats mit spezifischem Gott abrufen

#### 6. LLM-Integration (`/restapi/api/v1/llm/`)
- `POST /chats/{chat_id}/generate` - Götter-Chat-Antwort generieren (mit Streaming)
- `POST /gods/create` - Gott mit LLM-Unterstützung erstellen

#### 7. Health & Monitoring ('/restapi/')
- `GET /health` - Service-Gesundheitsstatus
- `GET /docs` - Swagger UI Dokumentation
- `GET /redoc` - ReDoc API Dokumentation

### Mehrwert des Backends

Das Backend bietet erheblichen Mehrwert durch:

1. **Zentrale Geschäftslogik**: Alle Geschäftsregeln sind im Backend implementiert

2. **Datenkonsistenz**: Transaktionale Datenbankoperationen gewährleisten Konsistenz bei gleichzeitigen Benutzerzugriffen

3. **Sicherheit**: JWT-basierte Authentifizierung, Input-Validierung und SQL-Injection-Schutz

4. **Skalierbarkeit**: Microservice-Architektur ermöglicht unabhängige Skalierung der Komponenten

5. **LLM-Orchestrierung**: Komplexe Integration mit externen LLM-Services und MCP-Tools

## Deployment & Kubernetes

Die Anwendung ist vollständig containerisiert und für Kubernetes-Deployment optimiert:

### Services:
- `theogony-frontend-service` (Port 8501)
- `theogony-backend-service` (Port 8000)
- `theogony-mcp-service` (Port 4200)
- `theogony-mariadb-service` (Port 3306)

### Deployment-Features:
- Health Checks für alle Services
- Resource Limits und Requests
- ConfigMaps für Umgebungsvariablen
- Persistent Volumes für Datenbankdaten
- LoadBalancer für externe Zugriffe


## Anforderungsabdeckung

| Anforderung | Implementierung | Begründung                                                                                                                                               |
|-------------|-----------------|----------------------------------------------------------------------------------------------------------------------------------------------------------|
| **AF-1: DevOps/Continuous Deployment** | Kubernetes + Docker + GitLab CI/CD | Vollständige Containerisierung aller Services mit automatisierter Deployment-Pipeline über Kubernetes-Manifeste (deploy/). Jeder Push triggert automatisches Deployment |
| **AF-2: Balance Komplexität/Nutzungsfreude** | Intuitive Streamlit-UI + komplexe Backend-Architektur | Einfache, selbsterklärende Benutzeroberfläche verbirgt komplexe Microservice-Architektur mit LLM-Integration, MCP-Protocol und Echtzeit-Streaming        |
| **AF-3: WebUI - Streamlit** | Streamlit-basierte Frontend-Anwendung | Vollständige Streamlit-Implementation mit Session-Management, Caching und responsivem Design für optimale Benutzererfahrung                              |
| **AF-4: Generative KI-Services** | myLab LLM + Wikipedia/DBpedia APIs | Ausschließliche Nutzung von myLab-LLM-Services (phi-4-multimodal) über MCP-Protocol; Integration kostenfreier externer APIs (Wikipedia, DBpedia) für Wissenserweiterung |
| **AF-4: Backend-Services (Optional)** | FastAPI REST-API + OpenAPI | Vollständige RESTful API mit automatischer Swagger/ReDoc-Dokumentation, RMM Level 2 Compliance, strukturierte Ressourcenverwaltung                       |
| **AF-5: Intuitive Bedienbarkeit** | Self-explaining UI + How-To Page | Streamlit-Interface erfordert keine Anleitung; optionale How-To-Seite für Tipps zur Erstellung von Göttern                                               |
| **AF-6: Stateful Backend** | FastAPI + MariaDB + JWT Auth | Vollständiges stateful Backend mit Benutzerverwaltung, Datenbank-persistierung, JWT-Authentifizierung und Account-Löschfunktion; klarer Mehrwert durch personalisierte Götter und Chat-Verläufe |
| **AF-6: Kubernetes Integration** | Komplette K8s-Manifeste | Services, Deployments, PVCs, Ingress für alle Komponenten; automatisierte Bereitstellung mit Health Checks und Resource Management                       |
| **AF-6: REST Prinzipien (RMM Level 2)** | RESTful API Design + HTTP-Verben | Korrekte Ressourcen-URLs, CRUD-Mapping auf HTTP-Verben, JSON-Repräsentationen, aussagekräftige HTTP-Status-Codes                                         |
| **AF-6: Benutzerverwaltung** | Registrierung + Login + Account-Löschung | Vollständige Nutzerverwaltung mit Registrierung, JWT-basiertem Login, Profil-Management und DSGVO-konformer Account-Löschung                             |
| **AF-7: Grafiken/Design-Elemente** | CC0/Open-Source Emojis + Custom Design | Verwendung lizenzfreier Unicode-Emojis; About-Seite mit Lizenz-Attributionen                                                                             |
| **AF-8: Dokumentation - README.md** | Strukturierte Single-Page-Dokumentation | Vollständige README.md mit Inhaltsverzeichnis, Architektur-Beschreibung, API-Dokumentation und Anforderungsabdeckung                                     |
| **AF-8: Swagger-UI Verlinkung** | Automatische FastAPI-Dokumentation | Links zu Swagger UI und ReDoc für vollständige API-Dokumentation; automatisch generiert und immer aktuell                                                |
| **AF-8: Backend-Mehrwert** | Personalisierung + Persistierung + LLM-Integration | Klarer Mehrwert durch benutzerspezifische Götter, persistente Chat-Verläufe, LLM-Orchestrierung und Multi-User-Fähigkeit                                 |
| **AF-8: Komplexitäts-Darstellung** | Microservice-Architektur + MCP-Protocol | Hervorhebung der besonderen Komplexität: MCP-Server für Toolcalling                                                                                      |
