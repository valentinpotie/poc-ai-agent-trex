document.addEventListener('DOMContentLoaded', () => {
    // --- Sélecteurs d'éléments DOM ---
    const gridDiv = document.querySelector('#myGrid');
    const chatInput = document.getElementById('chat-input');
    const sendBtn = document.getElementById('send-btn');
    const chatMessages = document.getElementById('chat-messages');
    const suggestionChips = document.querySelectorAll('.suggestion-chip');
    const chatContainer = document.getElementById('chat-container');
    const openChatFab = document.getElementById('open-chat-fab');
    const closeChatBtn = document.getElementById('close-chat-btn');
    
    // --- Variables d'état ---
    let gridApi;
    let isProcessing = false;
    let pendingPlan = null;

    // --- Initialisation d'AG Grid ---
    const columnDefs = [
        { field: "carrier_supplier", headerName: "Carrier" }, { field: "node_origin_code", headerName: "Origin" },
        { field: "node_destination_code", headerName: "Destination" }, { field: "equipment_type", headerName: "Equipment" },
        { field: "price", headerName: "Price", valueFormatter: p => p.data.price ? `${p.data.price} ${p.data.currency}` : '' }, { field: "cost_type", headerName: "Cost Type" },
    ];
    const gridOptions = { columnDefs, getRowId: p => p.data.id, rowMultiSelectWithClick: true, defaultColDef: { flex: 1, filter: true, editable: true, resizable: true } };
    gridApi = agGrid.createGrid(gridDiv, gridOptions);
    
    const refreshGridData = () => fetch('/api/costs').then(r => r.json()).then(d => {
        gridApi.setGridOption('rowData', d);
        setTimeout(() => gridApi.sizeColumnsToFit(), 100);
    });
    refreshGridData();
    
    // --- Fonctions principales de l'application ---

    async function processRequest(text) {
        if (isProcessing) {
            addMessage("Veuillez attendre la fin de l'analyse en cours.", 'assistant-message error');
            return;
        }
        isProcessing = true;
        pendingPlan = null;
        toggleChatInput(false);
        gridApi.deselectAll();

        addMessage(`Votre instruction : "${text}"`, 'user-message');
        chatInput.value = '';
        
        try {
            const response = await fetch('/api/process_text', {
                method: 'POST',
                body: JSON.stringify({ text }),
                headers: { 'Content-Type': 'application/json' }
            });
            const result = await response.json();
            if (!response.ok) throw new Error(result.error || `Erreur HTTP ! Statut : ${response.status}`);
            handleAiResponse(result);
        } catch (error) {
            // 👇 BLOC D'ERREUR AMÉLIORÉ 👇
            let errorMessage = `Erreur : ${error.message}`;
            if (error.message.includes('ThrottlingException')) {
                errorMessage = "Le service est très sollicité. Veuillez patienter quelques instants avant de réessayer.";
            }
            addMessage(errorMessage, 'assistant-message error');
        } finally {
            isProcessing = false;
            toggleChatInput(true);
        }
    }

    function handleAiResponse(result) {
        const { proposals = [], ai_analysis } = result;

        if (!proposals.length) {
            addMessage("Je n'ai trouvé aucune ligne correspondant à vos critères. Veuillez vérifier les logs et réessayer.", 'assistant-message error', { ai_analysis });
            return;
        }
        
        pendingPlan = result;
        
        let summary = `Analyse terminée ! Je m'apprête à **modifier ${proposals.length}** ligne(s). Veuillez vérifier les changements et approuver.`;
        
        addMessage(summary, 'assistant-message', result, true);
        highlightRows(proposals.map(p => p.original_row.id));
    }

    async function executePendingPlan() {
        if (!pendingPlan || !pendingPlan.proposals) return;
        
        const planForApi = { modifications: pendingPlan.proposals };

        try {
            const response = await fetch('/api/execute_plan', { 
                method: 'POST', 
                headers: { 'Content-Type': 'application/json' }, 
                body: JSON.stringify({ plan: planForApi }) 
            });
            const result = await response.json();
            if (result.status === 'success') {
                gridApi.setGridOption('rowData', result.updated_data);
                addMessage('Action effectuée avec succès !', 'assistant-message success');
            } else {
                addMessage("L'exécution a échoué.", 'assistant-message error');
            }
        } catch (error) {
            addMessage(`Erreur durant l'exécution : ${error.message}`, 'assistant-message error');
        } finally {
            pendingPlan = null;
        }
    }

    function addMessage(text, className, context = null, showButtons = false) {
        const msgDiv = document.createElement('div');
        msgDiv.className = `message ${className}`;
        msgDiv.innerHTML = `<p>${text.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')}</p>`;

        if (context) {
            if (context.proposals && context.proposals.length > 0) {
                const previewPanel = document.createElement('div');
                previewPanel.className = 'change-preview-container';
                context.proposals.slice(0, 5).forEach(p => {
                    previewPanel.innerHTML += `<p class="change-preview">➡️ **${p.original_row.carrier_supplier}** | ${p.original_row.node_origin_code} → ${p.original_row.node_destination_code} (${p.original_row.equipment_type}): <strong>${p.original_row.price}</strong> → <strong>${p.changed_row.price}</strong></p>`;
                });
                if (context.proposals.length > 5) {
                    previewPanel.innerHTML += `<p class="change-preview"><em>... et ${context.proposals.length - 5} autres changements.</em></p>`;
                }
                msgDiv.appendChild(previewPanel);
            }
            const logPanel = document.createElement('details');
            logPanel.className = 'log-panel';
            logPanel.innerHTML = `<summary>Voir l'analyse de l'IA</summary><pre>--- PLAN D'ACTION DE L'IA ---\n${JSON.stringify(context.ai_analysis.plan, null, 2)}</pre>`;
            msgDiv.appendChild(logPanel);
        }

        if (showButtons) {
            const buttonContainer = document.createElement('div');
            buttonContainer.className = 'button-container';
            const approveBtn = createButton('✅ Approuver', () => { executePendingPlan(); buttonContainer.remove(); });
            const rejectBtn = createButton('❌ Rejeter', () => { addMessage('Action rejetée.', 'assistant-message'); pendingPlan = null; buttonContainer.remove(); gridApi.deselectAll(); });
            buttonContainer.append(approveBtn, rejectBtn);
            msgDiv.appendChild(buttonContainer);
        }

        chatMessages.appendChild(msgDiv);
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }
    
    function createButton(text, onClick) {
        const btn = document.createElement('button'); btn.textContent = text; btn.onclick = onClick; return btn;
    }

    function highlightRows(rowIds) {
        gridApi.deselectAll();
        const uniqueIds = [...new Set(rowIds)];
        uniqueIds.forEach(id => {
            const rowNode = gridApi.getRowNode(id);
            if (rowNode) rowNode.setSelected(true, true);
        });
        if (uniqueIds.length > 0) {
            const firstNode = gridApi.getRowNode(uniqueIds[0]);
            if(firstNode) gridApi.ensureNodeVisible(firstNode, 'middle');
        }
    }

    // 👇 FONCTION ENTIÈREMENT MISE À JOUR 👇
    function toggleChatInput(enabled) {
        if (enabled) {
            setTimeout(() => {
                chatInput.disabled = false;
                sendBtn.disabled = false;
                sendBtn.innerHTML = 'Envoyer'; // On remet le texte d'origine
                chatInput.style.backgroundColor = 'white';
                chatInput.placeholder = "Ou cliquez sur une suggestion...";
            }, 2000);
        } else {
            chatInput.disabled = true;
            sendBtn.disabled = true;
            // Ajout d'un indicateur visuel animé
            sendBtn.innerHTML = '<span class="loading-dot">.</span><span class="loading-dot">.</span><span class="loading-dot">.</span>';
            chatInput.style.backgroundColor = '#f0f0f0';
            chatInput.placeholder = "Analyse en cours...";
        }
    }

    const openChat = () => {
        chatContainer.classList.remove('closed');
        openChatFab.classList.remove('visible');
        setTimeout(() => gridApi.sizeColumnsToFit(), 400);
    };
    const closeChat = () => {
        chatContainer.classList.add('closed');
        openChatFab.classList.add('visible');
        setTimeout(() => gridApi.sizeColumnsToFit(), 400);
    };
    closeChat(); // Ferme le chat au démarrage
    
    openChatFab.addEventListener('click', openChat);
    closeChatBtn.addEventListener('click', closeChat);

    sendBtn.addEventListener('click', () => {
        if (chatInput.value.trim()) {
            processRequest(chatInput.value.trim());
        }
    });

    chatInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter' && !sendBtn.disabled) {
            sendBtn.click();
        }
    });
    
    suggestionChips.forEach(chip => {
        chip.addEventListener('click', () => {
            const suggestionText = chip.textContent.replace(/"/g, '');
            chatInput.value = suggestionText;
            chatInput.focus();
        });
    });
});