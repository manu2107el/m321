#!/bin/bash

# --- Configuration ---
# The IP address and ports for the energy-management nodes
IP_ADDRESS="10.1.1.40"
NODE1_URL="http://${IP_ADDRESS}:2032"
NODE2_URL="http://${IP_ADDRESS}:2033"

# Define the mock consumption data as a associative array for reference
declare -A MOCK_CONSUMPTION=(
    ["thruster_back"]="0.60"
    ["thruster_front"]="0.60"
    ["thruster_front_left"]="0.20"
    ["thruster_front_right"]="0.20"
    ["thruster_bottom_left"]="0.20"
    ["thruster_bottom_right"]="0.20"
    ["laser"]="1.00"
    ["scanner"]="2.00"
    ["jumpdrive"]="0.00"
    ["shield_generator"]="0.00"
    ["engine_overdrive"]="0.00"
)

# --- Functions ---

# Function to find the active node and set its URL.
find_active_node() {
    echo "Checking for active node..."
    
    # Try node 1
    RESPONSE=$(curl -s --max-time 2 "${NODE1_URL}/status")
    if echo "${RESPONSE}" | grep -q '"role": "active"'; then
        ACTIVE_NODE_URL="${NODE1_URL}"
        echo "Active node found: ${ACTIVE_NODE_URL}"
        return 0 # Success
    fi

    # Try node 2
    RESPONSE=$(curl -s --max-time 2 "${NODE2_URL}/status")
    if echo "${RESPONSE}" | grep -q '"role": "active"'; then
        ACTIVE_NODE_URL="${NODE2_URL}"
        echo "Active node found: ${ACTIVE_NODE_URL}"
        return 0 # Success
    fi

    echo "Error: No active node found. Exiting." >&2
    return 1 # Failure
}

# Function to display the current status of the system.
get_status() {
    if [ -z "${ACTIVE_NODE_URL}" ]; then
        echo "Error: Active node URL is not set. Run find_active_node first." >&2
        return 1
    fi

    echo "--- System Status ---"
    STATUS_JSON=$(curl -s "${ACTIVE_NODE_URL}/status")
    
    if [ -n "${STATUS_JSON}" ]; then
        # Calculate total consumption using a simple loop
        local total_verbrauch=0
        for val in "${MOCK_CONSUMPTION[@]}"; do
            total_verbrauch=$(echo "scale=2; ${total_verbrauch} + ${val}" | bc)
        done
        
        # Use jq to parse the JSON and display relevant info
        AKKU_WS=$(echo "${STATUS_JSON}" | jq '.energy_storage.curr_Ws')
        CURRENT_W=$(echo "${STATUS_JSON}" | jq '.current_W')
        AKKU_KWH=$(echo "scale=2; ${AKKU_WS} / 3600000" | bc)
        CURRENT_MW=$(echo "scale=2; ${CURRENT_W} / 1000000" | bc)

        echo "Akku: ${AKKU_KWH} KWh"
        echo "Erzeugung: ${CURRENT_MW} MW"
        echo "Verbrauch: ${total_verbrauch} MW"
        echo "Performance: 100%"
    else
        echo "Failed to retrieve status." >&2
    fi
}

# Function to display the current limits of all components.
get_limits() {
    if [ -z "${ACTIVE_NODE_URL}" ]; then
        echo "Error: Active node URL is not set. Run find_active_node first." >&2
        return 1
    fi

    echo "--- Component Limits ---"
    LIMITS_JSON=$(curl -s "${ACTIVE_NODE_URL}/limits")
    
    if [ -n "${LIMITS_JSON}" ]; then
        # Parse the JSON and display limits and consumption
        echo "Component             Limit   Consumption"
        echo "-----------------------------------------"
        echo "${LIMITS_JSON}" | jq -r 'to_entries[] | .key, .value' | while read -r component_name; do
            read -r limit_value
            # Use printf to format the output into columns
            printf "%-20s %-5.0f%%  %-5s MW\n" \
                "${component_name}" \
                "$(echo "scale=0; ${limit_value} * 100" | bc)" \
                "${MOCK_CONSUMPTION[${component_name}]}"
        done
    else
        echo "Failed to retrieve limits." >&2
    fi
}

# Function to update a specific component's limit.
# Usage: update_limit <component_name> <limit_value>
update_limit() {
    if [ -z "${ACTIVE_NODE_URL}" ]; then
        echo "Error: Active node URL is not set. Run find_active_node first." >&2
        return 1
    fi
    
    local component_name="$1"
    local limit_value="$2"
    
    if [ -z "${component_name}" ] || [ -z "${limit_value}" ]; then
        echo "Usage: update_limit <component_name> <limit_value>" >&2
        return 1
    fi
    
    # Fetch current limits to avoid overwriting others
    local CURRENT_LIMITS=$(curl -s "${ACTIVE_NODE_URL}/limits")
    
    # Update the specific limit using jq
    local NEW_LIMITS=$(echo "${CURRENT_LIMITS}" | jq --arg key "${component_name}" --arg val "${limit_value}" '. | .[$key] = ($val | tonumber)')

    # Send the PUT request
    echo "Updating ${component_name} to ${limit_value}..."
    RESPONSE=$(echo "${NEW_LIMITS}" | curl -s -X PUT -H "Content-Type: application/json" --data-binary @- "${ACTIVE_NODE_URL}/limits")
    
    if echo "${RESPONSE}" | grep -q '"kind": "success"'; then
        echo "Update successful!"
    else
        echo "Update failed. Server response: ${RESPONSE}" >&2
    fi
}

# --- Main Script Logic ---
main() {
    # Check if necessary tools are installed
    if ! command -v curl &> /dev/null || ! command -v jq &> /dev/null || ! command -v bc &> /dev/null; then
        echo "Error: curl, jq, or bc is not installed. Please install them to run this script." >&2
        exit 1
    fi

    # Find the active node before any other operations
    if ! find_active_node; then
        exit 1
    fi

    # Display the current status and limits
    get_status
    echo ""
    get_limits
    
    # Ask for user input to update a limit
    echo ""
    read -p "Enter component to update (or press Enter to exit): " component_to_update
    
    # Check if the user entered a component name
    if [ -n "${component_to_update}" ]; then
        read -p "Enter new limit (0.0 to 1.0): " new_limit
        update_limit "${component_to_update}" "${new_limit}"
        echo ""
        get_limits
    fi
}

main "$@"
