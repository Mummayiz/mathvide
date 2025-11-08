import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { ArrowLeft, Download, Play, ChevronLeft, ChevronRight } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Card } from '../components/ui/card';
import { Badge } from '../components/ui/badge';
import { Progress } from '../components/ui/progress';
import StepCard from '../components/StepCard';
import { generatePDF } from '../utils/pdfGenerator';
import { toast } from 'sonner';
import axios from 'axios';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

export const SolutionPage = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const [solution, setSolution] = useState(null);
  const [loading, setLoading] = useState(true);
  const [currentStep, setCurrentStep] = useState(0);
  const [viewMode, setViewMode] = useState('all'); // 'all' or 'single'

  useEffect(() => {
    fetchSolution();
  }, [id]);

  const fetchSolution = async () => {
    try {
      setLoading(true);
      const response = await axios.get(`${API}/solution/${id}`);
      
      // Transform backend data to match frontend structure
      const transformedData = {
        id: response.data.id,
        problem: response.data.problem_text,
        confidence: response.data.confidence,
        solution: {
          steps: response.data.solution.steps,
          finalAnswer: response.data.solution.final_answer,
          verification: response.data.solution.verification
        },
        timestamp: response.data.created_at,
        imageUrl: response.data.image_url
      };
      
      setSolution(transformedData);
    } catch (error) {
      console.error('Error fetching solution:', error);
      toast.error('Solution not found');
      navigate('/');
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-background via-accent/30 to-background flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary mx-auto mb-4"></div>
          <p className="text-muted-foreground">Loading solution...</p>
        </div>
      </div>
    );
  }

  if (!solution) return null;

  const handleExportPDF = async () => {
    try {
      await generatePDF(solution);
      toast.success('PDF exported successfully!');
    } catch (error) {
      toast.error('Failed to export PDF');
      console.error(error);
    }
  };

  const handleSolveAnother = () => {
    navigate('/');
  };

  const totalSteps = solution.solution.steps.length;
  const progressPercentage = viewMode === 'single' ? ((currentStep + 1) / totalSteps) * 100 : 100;

  return (
    <div className="min-h-screen bg-gradient-to-br from-background via-accent/30 to-background">
      {/* Header */}
      <header className="border-b border-border/40 bg-card/50 backdrop-blur-sm sticky top-0 z-10">
        <div className="container mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <Button
              variant="ghost"
              onClick={() => navigate('/')}
              className="gap-2 hover:bg-primary/10"
            >
              <ArrowLeft className="w-4 h-4" />
              Back to Home
            </Button>
            <div className="flex gap-2">
              <Button
                variant="outline"
                onClick={() => setViewMode(viewMode === 'all' ? 'single' : 'all')}
                className="gap-2"
              >
                {viewMode === 'all' ? 'Single Step View' : 'All Steps View'}
              </Button>
            </div>
          </div>
        </div>
      </header>

      <main className="container mx-auto px-4 py-8">
        <div className="max-w-5xl mx-auto">
          {/* Extracted Problem */}
          <Card className="p-8 shadow-medium border-primary/10 mb-8">
            <h2 className="text-2xl font-bold mb-4">Extracted Problem</h2>
            <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
              <div className="flex-1">
                <p className="text-3xl font-semibold text-primary mb-2">{solution.problem}</p>
                <Badge variant="secondary" className="bg-primary/10 text-primary border-0">
                  Confidence: {(solution.confidence * 100).toFixed(0)}%
                </Badge>
              </div>
            </div>
          </Card>

          {/* Step-by-Step Solution */}
          <div className="mb-8">
            <div className="flex items-center justify-between mb-6">
              <h2 className="text-2xl font-bold">Step-by-Step Solution</h2>
              {viewMode === 'single' && (
                <div className="flex items-center gap-4">
                  <Button
                    variant="outline"
                    size="icon"
                    onClick={() => setCurrentStep(Math.max(0, currentStep - 1))}
                    disabled={currentStep === 0}
                  >
                    <ChevronLeft className="w-4 h-4" />
                  </Button>
                  <span className="text-sm font-medium text-muted-foreground">
                    Step {currentStep + 1} of {totalSteps}
                  </span>
                  <Button
                    variant="outline"
                    size="icon"
                    onClick={() => setCurrentStep(Math.min(totalSteps - 1, currentStep + 1))}
                    disabled={currentStep === totalSteps - 1}
                  >
                    <ChevronRight className="w-4 h-4" />
                  </Button>
                </div>
              )}
            </div>

            {viewMode === 'single' && (
              <Progress value={progressPercentage} className="mb-6 h-2" />
            )}

            {viewMode === 'all' ? (
              <div className="space-y-4">
                {solution.solution.steps.map((step, idx) => (
                  <StepCard key={idx} step={step} stepNumber={idx + 1} />
                ))}
              </div>
            ) : (
              <StepCard 
                step={solution.solution.steps[currentStep]} 
                stepNumber={currentStep + 1}
                highlighted
              />
            )}
          </div>

          {/* Final Answer */}
          <Card className="p-8 shadow-medium bg-accent/50 border-primary/20 mb-8">
            <h2 className="text-2xl font-bold mb-4">Final Answer</h2>
            <div className="bg-card p-6 rounded-lg border-2 border-primary/30 mb-4">
              <p className="text-4xl font-bold text-center text-primary">
                {solution.solution.finalAnswer}
              </p>
            </div>
            {solution.solution.verification && (
              <div className="border-l-4 border-primary pl-4 py-2">
                <h3 className="font-semibold text-sm mb-2">Verification:</h3>
                <p className="text-sm text-muted-foreground">{solution.solution.verification}</p>
              </div>
            )}
          </Card>

          {/* Video Tutorial Section */}
          <Card className="p-8 shadow-medium border-primary/10 mb-8">
            <div className="flex items-start gap-4">
              <div className="flex-shrink-0">
                <div className="w-12 h-12 rounded-full bg-primary/10 flex items-center justify-center">
                  <Play className="w-6 h-6 text-primary" />
                </div>
              </div>
              <div className="flex-1">
                <h3 className="text-xl font-bold mb-2">Video Solution Tutorial</h3>
                <p className="text-muted-foreground mb-4">
                  An animated video tutorial demonstrating this solution step-by-step will be generated. 
                  The video will include visual animations, equation transformations, and voice-over explanations.
                </p>
                <div className="bg-muted rounded-lg p-8 text-center">
                  <Play className="w-16 h-16 mx-auto mb-4 text-muted-foreground" />
                  <p className="text-sm text-muted-foreground">Video generation feature (prototype mode)</p>
                </div>
              </div>
            </div>
          </Card>

          {/* Actions */}
          <div className="flex flex-col sm:flex-row gap-4 justify-center">
            <Button
              size="lg"
              onClick={handleSolveAnother}
              className="gap-2 bg-card text-foreground hover:bg-muted border border-primary/20"
            >
              Solve Another Problem
            </Button>
            <Button
              size="lg"
              onClick={handleExportPDF}
              className="gap-2 bg-primary hover:bg-primary-dark"
            >
              <Download className="w-5 h-5" />
              Export as PDF
            </Button>
          </div>
        </div>
      </main>

      {/* Footer */}
      <footer className="border-t border-border/40 mt-16 py-6">
        <div className="container mx-auto px-4 text-center text-sm text-muted-foreground">
          <p>Made with Emergent</p>
        </div>
      </footer>
    </div>
  );
};

export default SolutionPage;
