document.addEventListener('DOMContentLoaded', () => {
    
    const tabBtns = document.querySelectorAll('.tab-btn');
    const tabContents = document.querySelectorAll('.tab-content');
    const solveBtn = document.getElementById('solve-btn');
    const extractBtn = document.getElementById('extract-btn');
    const dropZone = document.getElementById('drop-zone');
    const fileInput = document.getElementById('pdf-file');
    const textArea = document.getElementById('problem-text');
    
    // UI Elements
    const loadIndicator = document.getElementById('loading-indicator');
    const resultsWrapper = document.getElementById('results-wrapper');
    const varsList = document.getElementById('vars-list');
    const constraintsList = document.getElementById('constraints-list');
    const pyomoCode = document.getElementById('pyomo-code');
    const solverLogs = document.getElementById('solver-logs');
    const solverFeedback = document.getElementById('solver-feedback');
    const iterCount = document.getElementById('iter-count');
    const finalStatus = document.getElementById('final-status');

    let activeTab = 'text-input';

    // Tab Switching
    tabBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            tabBtns.forEach(b => b.classList.remove('active'));
            tabContents.forEach(c => c.classList.remove('active'));
            
            btn.classList.add('active');
            activeTab = btn.getAttribute('data-target');
            document.getElementById(activeTab).classList.add('active');

            if (activeTab === 'pdf-input') {
                solveBtn.style.display = 'none';
                extractBtn.style.display = 'block';
            } else {
                solveBtn.style.display = 'block';
                extractBtn.style.display = 'none';
            }
        });
    });

    // File Upload Handling
    dropZone.addEventListener('click', () => fileInput.click());
    
    dropZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropZone.style.borderColor = '#6366f1';
    });

    dropZone.addEventListener('dragleave', () => {
        dropZone.style.borderColor = 'rgba(255, 255, 255, 0.1)';
    });

    dropZone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropZone.style.borderColor = 'rgba(255, 255, 255, 0.1)';
        if (e.dataTransfer.files.length) {
            fileInput.files = e.dataTransfer.files;
            dropZone.innerHTML = `<p class="highlight">Loaded: ${fileInput.files[0].name}</p>`;
        }
    });

    fileInput.addEventListener('change', () => {
        if (fileInput.files.length) {
            dropZone.innerHTML = `<p class="highlight">Loaded: ${fileInput.files[0].name}</p>`;
        }
    });

    // Extract PDF
    extractBtn.addEventListener('click', async () => {
        if (!fileInput.files.length) {
            alert("Please select a PDF file first.");
            return;
        }

        extractBtn.textContent = 'Extracting...';
        extractBtn.disabled = true;

        const formData = new FormData();
        formData.append('file', fileInput.files[0]);

        try {
            const res = await fetch('/api/extract-pdf', {
                method: 'POST',
                body: formData
            });
            const data = await res.json();
            
            if (res.ok) {
                // Switch back to text tab to allow editing
                textArea.value = data.text;
                document.querySelector('[data-target="text-input"]').click();
            } else {
                alert(data.detail);
            }
        } catch (e) {
            alert("Failed to extract PDF: " + e.message);
        } finally {
            extractBtn.textContent = 'Extract Text from PDF';
            extractBtn.disabled = false;
        }
    });

    // Generate Model
    solveBtn.addEventListener('click', async () => {
        const text = textArea.value.trim();
        if (!text) {
            alert("Please enter a problem description.");
            return;
        }

        // Reset UI
        resultsWrapper.classList.add('hidden');
        solveBtn.disabled = true;
        loadIndicator.classList.remove('hidden');
        
        const currentAgentEl = document.getElementById('current-agent');
        currentAgentEl.textContent = "Interpreter: Extracting Schema..."; 
        currentAgentEl.style.color = "var(--primary)";
        
        const timelineList = document.getElementById('timeline-list');
        timelineList.innerHTML = '';
        
        let finalData = {
            schema: null,
            pyomo_code: null,
            output: null,
            feedback: null,
            iterations: 0,
            success: false
        };

        try {
            const res = await fetch('/api/solve', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ problem_description: text })
            });
            
            const reader = res.body.getReader();
            const decoder = new TextDecoder("utf-8");
            
            while(true) {
                const {done, value} = await reader.read();
                if(done) break;
                
                const chunk = decoder.decode(value, {stream: true});
                const lines = chunk.split('\n').filter(l => l.trim() !== '');
                
                for(const line of lines) {
                    try {
                        const event = JSON.parse(line);
                        
                        if (event.error) {
                            addTimelineEvent("error", "Pipeline Error: " + event.error.detail);
                            finalData.feedback = "Fatal Pipeline Error: " + event.error.detail;
                            currentAgentEl.textContent = "Pipeline Crashed";
                            currentAgentEl.style.color = "var(--error)";
                            continue;
                        }

                        for(const [nodeName, state_updates] of Object.entries(event)) {
                            // Update our running final state 
                            if(state_updates.schema !== undefined) finalData.schema = state_updates.schema;
                            if(state_updates.pyomo_code !== undefined) finalData.pyomo_code = state_updates.pyomo_code;
                            if(state_updates.final_output !== undefined) finalData.output = state_updates.final_output;
                            if(state_updates.feedback !== undefined) finalData.feedback = state_updates.feedback;
                            if(state_updates.iteration_count !== undefined) finalData.iterations = state_updates.iteration_count;
                            if(state_updates.verification_success !== undefined) finalData.success = state_updates.verification_success;

                            // Add to timeline and update next active agent
                            let msg = "";
                            if(nodeName === 'interpreter') {
                                msg = "Extracted variables and constraints. Handing to Verifier...";
                                currentAgentEl.textContent = "Interpreter Verifier: Checking Logic...";
                                currentAgentEl.style.color = "var(--info)";
                            }
                            else if(nodeName === 'interpreter_verifier') {
                                if(state_updates.interpreter_success !== false) {
                                    msg = "Logic looks perfect! Handing to Formulator.";
                                    currentAgentEl.textContent = "Formulator: Generating Pyomo Code...";
                                    currentAgentEl.style.color = "var(--success)";
                                } else {
                                    msg = `Missing logic detected: ${state_updates.interpreter_feedback}`;
                                    currentAgentEl.textContent = `Interpreter: Re-Extracting Schema... (Iteration ${state_updates.interpreter_iteration_count || 1})`;
                                    currentAgentEl.style.color = "var(--primary)";
                                }
                            }
                            else if(nodeName === 'formulator') {
                                msg = "Generated Pyomo Code. Handing to Verifier...";
                                currentAgentEl.textContent = "Verifier: Running and Testing Code...";
                                currentAgentEl.style.color = "var(--info)";
                            }
                            else if(nodeName === 'verifier') {
                                if(state_updates.verification_success) {
                                    msg = "Code tests passed! Feasible solution found.";
                                    currentAgentEl.textContent = "Complete!";
                                    currentAgentEl.style.color = "var(--success)";
                                } else {
                                    msg = `Warning: ${state_updates.feedback || 'Solver failed'}`;
                                    currentAgentEl.textContent = `Formulator: Generating Pyomo Code... (Iteration ${finalData.iterations + 1})`;
                                    currentAgentEl.style.color = "var(--success)";
                                }
                            }
                            
                            
                            addTimelineEvent(nodeName, msg);
                            
                            // Incrementally render results as agents finish
                            populateResults(finalData);
                            if (finalData.schema) {
                                resultsWrapper.classList.remove('hidden');
                            }
                        }
                    } catch(jsonErr) {
                        console.error("Parse fail on chunk line:", line);
                    }
                }
            }
            
            // Stream is finished entirely
            populateResults(finalData);
            if (finalData.schema) {
                resultsWrapper.classList.remove('hidden');
            }
            // Auto-scroll to the bottom of results
            resultsWrapper.scrollIntoView({ behavior: 'smooth' });
            
        } catch (e) {
            alert("Failed to connect to the pipeline: " + e.message);
        } finally {
            solveBtn.disabled = false;
            loadIndicator.classList.add('hidden');
        }
    });

    function addTimelineEvent(node, message) {
        const timelineList = document.getElementById('timeline-list');
        let iconLevel = "info";
        if(message.includes('Warning') || node === 'error') iconLevel = "error";
        
        timelineList.innerHTML += `
            <li class="timeline-item ${node}">
                <span class="node-badge">${node}</span>
                <span class="node-msg">${message}</span>
            </li>
        `;
    }

    function populateResults(data) {
        // Schema rendering
        varsList.innerHTML = '';
        constraintsList.innerHTML = '';

        if (data.schema) {
            // Render Parameters inside Decision Variables col for simplicity
            data.schema.parameters.forEach(p => {
                varsList.innerHTML += `<li><strong>${p.name} (Parameter)</strong>${p.description}</li>`;
            });
            
            data.schema.variables.forEach(v => {
                varsList.innerHTML += `<li><strong>${v.name} (Variable)</strong>Type: ${v.type}<br>${v.description}</li>`;
            });

            data.schema.constraints.forEach(c => {
                constraintsList.innerHTML += `<li><strong>${c.name} (${c.type})</strong>${c.description}</li>`;
            });
            
            constraintsList.innerHTML += `<li><strong>Objective: ${data.schema.objective.sense}</strong>${data.schema.objective.description}</li>`;
        }

        // Code rendering
        if (!data.pyomo_code && data.iterations === 0 && !data.feedback) {
            // Pipeline is still actively running the Formulator/Verifier!
            pyomoCode.textContent = "# Handing off to the Formulator... LLM is generating Pyomo Code layout...";
            iterCount.textContent = "Iterations: 0";
            solverLogs.textContent = "Waiting for code execution logs...";
            finalStatus.textContent = "GENERATING...";
            finalStatus.className = "stat status-badge info";
            solverFeedback.classList.add('hidden');
        } else {
            // Processing is far enough along to have real code or real errors
            pyomoCode.textContent = data.pyomo_code || "# No code generated successfully.";
            iterCount.textContent = `Iterations: ${data.iterations}`;
            solverLogs.textContent = data.output || "No stdout from solver.";
            
            if (data.success) {
                finalStatus.textContent = "SUCCESS";
                finalStatus.className = "stat status-badge success";
                solverFeedback.classList.add('hidden');
            } else {
                finalStatus.textContent = "FAILED";
                finalStatus.className = "stat status-badge error";
                solverFeedback.textContent = data.feedback || "Solver failed without specific feedback.";
                solverFeedback.classList.remove('hidden');
            }
        }
    }
});
