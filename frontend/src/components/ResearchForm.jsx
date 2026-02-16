import React, { useState } from 'react';
import { motion } from 'framer-motion';
import { Dna, Search, FileText, Activity } from 'lucide-react';
import GenomeSelect from './GenomeSelect';

const ResearchForm = ({ onSubmit, isLoading }) => {
    const [gene, setGene] = useState('');
    const [variant, setVariant] = useState('');
    const [assembly, setAssembly] = useState('GRCh38');
    const [phenotype, setPhenotype] = useState('');

    const handleSubmit = (e) => {
        e.preventDefault();
        if (gene && variant) {
            onSubmit({ gene, variant, assembly, phenotype });
        }
    };

    return (
        <motion.div
            className="glass-card"
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5 }}
        >
            <form onSubmit={handleSubmit} className="research-form flex flex-col gap-6">

                {/* Gene & Variant Row */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    <div className="form-group">
                        <label htmlFor="gene" className="flex items-center gap-2">
                            <Dna size={18} className="text-blue-400" />
                            Gene Symbol
                        </label>
                        <input
                            type="text"
                            id="gene"
                            value={gene}
                            onChange={(e) => setGene(e.target.value)}
                            placeholder="e.g. HBB"
                            required
                            disabled={isLoading}
                            className="glass-input"
                        />
                    </div>

                    <div className="form-group">
                        <label htmlFor="variant" className="flex items-center gap-2">
                            <Search size={18} className="text-purple-400" />
                            Variant (HGVS/VCF)
                        </label>
                        <input
                            type="text"
                            id="variant"
                            value={variant}
                            onChange={(e) => setVariant(e.target.value)}
                            placeholder="e.g. 11-5227002-A-G"
                            required
                            disabled={isLoading}
                            className="glass-input"
                        />
                    </div>
                </div>

                {/* Genome Build Dropdown */}
                <GenomeSelect
                    value={assembly}
                    onChange={setAssembly}
                    disabled={isLoading}
                />

                {/* Phenotype / Clinical Context */}
                <div className="form-group">
                    <label htmlFor="phenotype" className="flex items-center gap-2">
                        <Activity size={18} className="text-emerald-400" />
                        Clinical Phenotype / Symptoms
                    </label>
                    <textarea
                        id="phenotype"
                        value={phenotype}
                        onChange={(e) => setPhenotype(e.target.value)}
                        placeholder="Describe the patient's symptoms or phenotype (optional)..."
                        disabled={isLoading}
                        className="glass-textarea"
                        rows={3}
                    />
                </div>

                <button
                    type="submit"
                    className="submit-btn flex items-center justify-center gap-2"
                    disabled={isLoading}
                >
                    {isLoading ? (
                        <>
                            <motion.div
                                animate={{ rotate: 360 }}
                                transition={{ duration: 1, repeat: Infinity, ease: "linear" }}
                            >
                                <Dna size={20} />
                            </motion.div>
                            Sequencing...
                        </>
                    ) : (
                        <>
                            <FileText size={20} />
                            Generate Clinical Report
                        </>
                    )}
                </button>
            </form>
        </motion.div>
    );
};

export default ResearchForm;
