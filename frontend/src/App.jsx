import React, { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Dna } from 'lucide-react';
import ResearchForm from './components/ResearchForm';
import ReportView from './components/ReportView';

function App() {
    const [report, setReport] = useState(null);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState(null);

    const handleResearch = async (formData) => {
        setLoading(true);
        setError(null);
        setReport(null);

        const { gene, variant, assembly, phenotype } = formData;

        try {
            const response = await fetch('/webhook/hbb-research', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    gene,
                    variant,
                    assembly,
                    phenotype
                }),
            });

            if (!response.ok) {
                throw new Error(`Error: ${response.status} ${response.statusText}`);
            }

            const markdown = await response.text();
            setReport(markdown);

        } catch (err) {
            console.error(err);
            setError(err.message || 'Failed to fetch report');
        } finally {
            setLoading(false);
        }
    };

    return (
        <>
            <div className="background-animation">
                <div className="dna-strand"></div>
                <div className="dna-strand"></div>
            </div>

            <div className="app-container">
                <motion.header
                    className="app-header"
                    initial={{ opacity: 0, y: -50 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.8 }}
                >
                    <div className="flex justify-center mb-4">
                        <Dna size={64} className="text-blue-500" />
                    </div>
                    <h1 className="title-gradient">HBB Research Agent</h1>
                    <p>Next-Gen Clinical Bioinformatics Assistant</p>
                </motion.header>

                <main className="app-main flex flex-col gap-8">
                    <ResearchForm onSubmit={handleResearch} isLoading={loading} />

                    <AnimatePresence>
                        {error && (
                            <motion.div
                                className="glass-card border-red-500/50 bg-red-900/20 text-red-200 text-center p-4"
                                initial={{ opacity: 0, height: 0 }}
                                animate={{ opacity: 1, height: 'auto' }}
                                exit={{ opacity: 0, height: 0 }}
                            >
                                {error}
                            </motion.div>
                        )}

                        {report && (
                            <motion.div
                                initial={{ opacity: 0, y: 40 }}
                                animate={{ opacity: 1, y: 0 }}
                                transition={{ duration: 0.6 }}
                            >
                                <ReportView markdown={report} />
                            </motion.div>
                        )}
                    </AnimatePresence>
                </main>

                <footer className="app-footer">
                    <p>Powered by n8n, Python, and Google Gemini • Supports GRCh37/38</p>
                </footer>
            </div>
        </>
    );
}

export default App;
