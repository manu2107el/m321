#!/bin/bash

# Station Bridge Module für das Module Loader System
# Pfad: modules/station-bridge/index.sh

# Farben für bessere Darstellung
RED='\033[0;31m'
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Konfiguration
ARTEMIS_URL="http://10.1.1.40:2024/RPC2"
AZURA_URL="http://10.1.1.40:2030"

# Banner anzeigen
show_banner() {
    echo -e "${CYAN}╔══════════════════════════════════════╗${NC}"
    echo -e "${CYAN}║          STATION BRIDGE              ║${NC}"
    echo -e "${CYAN}║    XML-RPC ↔ REST Gateway           ║${NC}"
    echo -e "${CYAN}╚══════════════════════════════════════╝${NC}"
    echo
    echo -e "${BLUE}Artemis Station (XML-RPC):${NC} $ARTEMIS_URL"
    echo -e "${BLUE}Azura Station (REST):${NC} $AZURA_URL"
    echo
}

# Hilfsfunktionen
log() { echo -e "${BLUE}[$(date '+%H:%M:%S')]${NC} $1"; }
success() { echo -e "${GREEN}[✓]${NC} $1"; }
error() { echo -e "${RED}[✗]${NC} $1" >&2; }
warn() { echo -e "${YELLOW}[!]${NC} $1"; }

# Dependency Check
check_dependencies() {
    local deps=("curl" "jq" "base64")
    local missing=()
    
    for dep in "${deps[@]}"; do
        if ! command -v "$dep" &> /dev/null; then
            missing+=("$dep")
        fi
    done
    
    if [ ${#missing[@]} -ne 0 ]; then
        error "Fehlende Abhängigkeiten: ${missing[*]}"
        echo "Installieren Sie diese mit:"
        echo "  Ubuntu/Debian: sudo apt install curl jq coreutils"
        echo "  CentOS/RHEL: sudo yum install curl jq coreutils"
        echo "  macOS: brew install curl jq coreutils"
        return 1
    fi
    return 0
}

# Nachricht an Azura senden
send_to_azura() {
    local sender="$1"
    local message="$2"
    
    log "Sende an Azura Station..."
    echo -e "  ${YELLOW}Absender:${NC} $sender"
    echo -e "  ${YELLOW}Nachricht:${NC} $message"
    
    local base64_msg=$(echo -n "$message" | base64 -w 0)
    
    local response=$(curl -s -X POST "$AZURA_URL/put_message" \
        -H "Content-Type: application/json" \
        -d "{\"sending_station\":\"$sender\",\"base64data\":\"$base64_msg\"}" 2>/dev/null)
    
    if echo "$response" | jq -e '.kind == "success"' > /dev/null 2>&1; then
        success "Nachricht erfolgreich an Azura gesendet"
    else
        error "Azura Fehler: $response"
        return 1
    fi
}

# Nachrichten von Azura empfangen
receive_from_azura() {
    log "Empfange Nachrichten von Azura Station..."
    
    local response=$(curl -s "$AZURA_URL/messages_for_other_stations" 2>/dev/null)
    
    if echo "$response" | jq -e '.kind == "success"' > /dev/null 2>&1; then
        local count=$(echo "$response" | jq '.received_messages | length' 2>/dev/null || echo 0)
        
        if [ "$count" -gt 0 ]; then
            success "Azura hat $count Nachricht(en):"
            echo "$response" | jq -r '.received_messages[] | "  → Für \(.dest): \(.base64data | @base64d)"' 2>/dev/null
            echo
            # Für Bridge-Funktion: Response zurückgeben
            echo "$response"
        else
            log "Keine neuen Nachrichten von Azura"
        fi
    else
        error "Konnte Nachrichten von Azura nicht abrufen"
        error "Response: $response"
        return 1
    fi
}

# Einfache XML-RPC Nachricht an Artemis senden
send_to_artemis() {
    local sender="$1"
    local message="$2"
    
    log "Sende an Artemis Station..."
    echo -e "  ${YELLOW}Absender:${NC} $sender"
    echo -e "  ${YELLOW}Nachricht:${NC} $message"
    
    # XML-RPC Request erstellen
    local xml="<?xml version=\"1.0\"?>
<methodCall>
<methodName>send</methodName>
<params>
<param><value><string>$sender</string></value></param>
<param><value><array><data>"

    # String zu ByteArray konvertieren
    for (( i=0; i<${#message}; i++ )); do
        xml="$xml<value><i4>$(printf "%d" "'${message:$i:1}")</i4></value>"
    done
    
    xml="$xml</data></array></value></param>
</params>
</methodCall>"

    local response=$(curl -s -X POST "$ARTEMIS_URL" \
        -H "Content-Type: text/xml" \
        -d "$xml" 2>/dev/null)

    if echo "$response" | grep -q "<fault>"; then
        error "Artemis XML-RPC Fehler:"
        echo "$response" | grep -o '<string>[^<]*</string>' | sed 's/<[^>]*>//g'
        return 1
    else
        local result=$(echo "$response" | grep -o '<string>[^<]*</string>' | sed 's/<[^>]*>//g' | head -n1)
        success "Nachricht an Artemis gesendet - Antwort: ${result:-OK}"
    fi
}

# Nachrichten von Artemis empfangen (vereinfacht)
receive_from_artemis() {
    log "Empfange Nachrichten von Artemis Station..."
    
    local xml="<?xml version=\"1.0\"?>
<methodCall>
<methodName>receive</methodName>
<params></params>
</methodCall>"

    local response=$(curl -s -X POST "$ARTEMIS_URL" \
        -H "Content-Type: text/xml" \
        -d "$xml" 2>/dev/null)

    if echo "$response" | grep -q "<fault>"; then
        error "Artemis receive Fehler"
        return 1
    elif echo "$response" | grep -q "<array>"; then
        success "Artemis hat Nachrichten (vereinfachte Anzeige)"
        warn "Vollständiges XML-Parsing nicht implementiert"
        echo "Raw Response für Debug:"
        echo "$response"
    else
        log "Keine Nachrichten von Artemis"
    fi
}

# Bridge: Azura → Artemis
bridge_azura_to_artemis() {
    echo -e "${CYAN}═══ BRIDGE: Azura → Artemis ═══${NC}"
    
    local response=$(curl -s "$AZURA_URL/messages_for_other_stations" 2>/dev/null)
    
    if echo "$response" | jq -e '.kind == "success"' > /dev/null 2>&1; then
        local messages=$(echo "$response" | jq -r '.received_messages[]? | @base64 "\(.dest)|\(.base64data)"' 2>/dev/null)
        
        if [ -n "$messages" ]; then
            local count=0
            while IFS='|' read -r dest base64_data; do
                if [ -n "$dest" ] && [ -n "$base64_data" ]; then
                    local decoded=$(echo "$base64_data" | base64 -d 2>/dev/null)
                    if [ -n "$decoded" ]; then
                        log "Übertrage Nachricht: '$decoded'"
                        send_to_artemis "Azura Bridge" "$decoded"
                        count=$((count + 1))
                        echo
                    fi
                fi
            done <<< "$messages"
            
            if [ $count -gt 0 ]; then
                success "Bridge-Transfer abgeschlossen: $count Nachrichten übertragen"
            else
                log "Keine gültigen Nachrichten zu übertragen gefunden"
            fi
        else
            log "Keine Nachrichten von Azura zu übertragen"
        fi
    else
        error "Konnte Nachrichten von Azura nicht abrufen"
        return 1
    fi
}

# Verbindungstest
test_connections() {
    echo -e "${CYAN}═══ VERBINDUNGSTEST ═══${NC}"
    
    # Test Azura
    log "Teste Azura Station..."
    local azura_response=$(curl -s -m 5 "$AZURA_URL/messages_for_other_stations" 2>/dev/null)
    if echo "$azura_response" | jq -e '.kind' > /dev/null 2>&1; then
        success "Azura Station erreichbar"
    else
        error "Azura Station nicht erreichbar oder antwortet nicht korrekt"
        echo "Response: $azura_response"
    fi
    
    echo
    
    # Test Artemis
    log "Teste Artemis Station..."
    local artemis_test=$(curl -s -m 5 -X POST "$ARTEMIS_URL" \
        -H "Content-Type: text/xml" \
        -d "<?xml version=\"1.0\"?><methodCall><methodName>receive</methodName><params></params></methodCall>" 2>/dev/null)
    
    if echo "$artemis_test" | grep -q "methodResponse"; then
        success "Artemis Station erreichbar"
    else
        error "Artemis Station nicht erreichbar oder antwortet nicht korrekt"
        echo "Response: $artemis_test"
    fi
    
    echo
}

# Daemon-Modus
daemon_mode() {
    echo -e "${CYAN}═══ BRIDGE DAEMON-MODUS ═══${NC}"
    warn "Bridge läuft im Dauerbetrieb (Strg+C zum Beenden)"
    echo
    
    local iterations=0
    while true; do
        iterations=$((iterations + 1))
        echo -e "${BLUE}--- Iteration $iterations ---${NC}"
        
        bridge_azura_to_artemis
        
        echo
        log "Warte 10 Sekunden bis zum nächsten Durchlauf..."
        
        # Interruptible sleep
        for i in {10..1}; do
            echo -n -e "\rNächster Durchlauf in $i Sekunden... "
            sleep 1
        done
        echo
        echo
    done
}

# Hauptmenü
show_menu() {
    clear
    show_banner
    
    echo -e "${YELLOW}═══ HAUPTMENÜ ═══${NC}"
    echo "1) Test: Nachricht an Azura senden"
    echo "2) Test: Nachricht an Artemis senden"
    echo "3) Nachrichten von Azura empfangen"
    echo "4) Nachrichten von Artemis empfangen"
    echo "5) Bridge: Azura → Artemis (einmalig)"
    echo "6) Bridge im Daemon-Modus starten"
    echo "7) Verbindungstest durchführen"
    echo "0) Zurück zum Hauptsystem"
    echo
    echo -n "Ihre Auswahl: "
}

# Signal Handler für sauberes Beenden
cleanup() {
    echo
    log "Bridge-Modul wird beendet..."
    exit 0
}

trap cleanup INT TERM

# Hauptfunktion
main() {
    # Banner anzeigen
    show_banner
    
    # Dependencies prüfen
    if ! check_dependencies; then
        echo
        echo -n "Drücken Sie Enter um fortzufahren..."
        read -r
        return 1
    fi
    
    success "Alle Abhängigkeiten verfügbar"
    echo
    
    # Hauptloop
    while true; do
        show_menu
        read -r choice
        echo
        
        case "$choice" in
            1)
                echo -e "${CYAN}═══ NACHRICHT AN AZURA SENDEN ═══${NC}"
                read -p "Absender-Station: " sender
                read -p "Nachricht: " message
                echo
                send_to_azura "$sender" "$message"
                ;;
            2)
                echo -e "${CYAN}═══ NACHRICHT AN ARTEMIS SENDEN ═══${NC}"
                read -p "Absender-Station: " sender
                read -p "Nachricht: " message
                echo
                send_to_artemis "$sender" "$message"
                ;;
            3)
                echo -e "${CYAN}═══ VON AZURA EMPFANGEN ═══${NC}"
                receive_from_azura > /dev/null
                ;;
            4)
                echo -e "${CYAN}═══ VON ARTEMIS EMPFANGEN ═══${NC}"
                receive_from_artemis
                ;;
            5)
                bridge_azura_to_artemis
                ;;
            6)
                daemon_mode
                ;;
            7)
                test_connections
                ;;
            0)
                log "Kehre zum Hauptsystem zurück..."
                return 0
                ;;
            *)
                error "Ungültige Auswahl!"
                ;;
        esac
        
        if [ "$choice" != "6" ]; then
            echo
            echo -n "Drücken Sie Enter um fortzufahren..."
            read -r
        fi
    done
}

# Modul starten
main