import React from 'react';
import { Settings2 } from 'lucide-react';

const GenomeSelect = ({ value, onChange, disabled }) => {
    return (
        <div className="form-group">
            <label htmlFor="assembly" className="flex items-center gap-2">
                <Settings2 size={16} />
                Genome Build
            </label>
            <div className="select-wrapper">
                <select
                    id="assembly"
                    value={value}
                    onChange={(e) => onChange(e.target.value)}
                    disabled={disabled}
                    className="glass-input"
                >
                    <option value="GRCh38">GRCh38 (hg38) - Current Standard</option>
                    <option value="GRCh37">GRCh37 (hg19) - Legacy Clinical</option>
                </select>
                <div className="select-arrow"></div>
            </div>
        </div>
    );
};

export default GenomeSelect;
