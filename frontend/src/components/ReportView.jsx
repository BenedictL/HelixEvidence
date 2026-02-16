import React from 'react';
import Markdown from 'react-markdown';

const ReportView = ({ markdown }) => {
    return (
        <div className="glass-card report-view">
            <Markdown>{markdown}</Markdown>
        </div>
    );
};

export default ReportView;
