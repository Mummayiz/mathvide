import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Upload, History, Image as ImageIcon } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Card } from '../components/ui/card';
import HistoryDrawer from '../components/HistoryDrawer';
import ImageUploader from '../components/ImageUploader';
import { toast } from 'sonner';
import axios from 'axios';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

export const HomePage = () => {
  const [historyOpen, setHistoryOpen] = useState(false);
  const [solving, setSolving] = useState(false);
  const [historyCount, setHistoryCount] = useState(0);
  const navigate = useNavigate();

  // Fetch history count on mount
  useEffect(() => {
    fetchHistoryCount();
  }, []);

  const fetchHistoryCount = async () => {
    try {
      const response = await axios.get(`${API}/history`);
      setHistoryCount(response.data.length);
    } catch (error) {
      console.error('Error fetching history count:', error);
    }
  };

  const handleImageUpload = async (imageFile) => {
    setSolving(true);
    try {
      // Create form data
      const formData = new FormData();
      formData.append('file', imageFile);
      
      // Send to backend
      const response = await axios.post(`${API}/solve`, formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      });
      
      toast.success('Problem extracted and solved!');
      
      // Update history count
      setHistoryCount(prev => prev + 1);
      
      // Navigate to solution page
      navigate(`/solution/${response.data.id}`);
    } catch (error) {
      toast.error('Failed to process image. Please try again.');
      console.error('Error:', error);
    } finally {
      setSolving(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-background via-accent/30 to-background">
      {/* Header */}
      <header className="border-b border-border/40 bg-card/50 backdrop-blur-sm sticky top-0 z-10">
        <div className="container mx-auto px-4 py-4 flex items-center justify-between">
          <div>
            <h1 className="text-3xl md:text-4xl font-bold bg-gradient-to-r from-primary to-primary-dark bg-clip-text text-transparent">
              AI Math Problem Solver
            </h1>
            <p className="text-muted-foreground text-sm mt-1">Upload any math problem and get step-by-step solutions</p>
          </div>
          <Button
            variant="outline"
            size="lg"
            onClick={() => setHistoryOpen(true)}
            className="gap-2 border-primary/20 hover:border-primary/40 hover:bg-primary/5"
          >
            <History className="w-5 h-5" />
            <span>History ({historyCount})</span>
          </Button>
        </div>
      </header>

      {/* Main Content */}
      <main className="container mx-auto px-4 py-12">
        <div className="max-w-4xl mx-auto">
          {/* Upload Section */}
          <Card className="shadow-strong border-primary/10 overflow-hidden">
            <div className="p-8 md:p-12">
              <div className="text-center mb-8">
                <div className="inline-flex items-center justify-center w-20 h-20 rounded-full bg-primary/10 mb-4">
                  <ImageIcon className="w-10 h-10 text-primary" />
                </div>
                <h2 className="text-2xl md:text-3xl font-bold mb-3">Upload Your Math Problem</h2>
                <p className="text-muted-foreground max-w-xl mx-auto">
                  Take a photo or upload an image of any math problem — handwritten, printed, or screenshot.
                  Our AI will extract and solve it step by step.
                </p>
              </div>
              
              <ImageUploader onUpload={handleImageUpload} loading={solving} />
            </div>
          </Card>

          {/* Features */}
          <div className="grid md:grid-cols-3 gap-6 mt-12">
            {[
              {
                icon: '📸',
                title: 'Image Recognition',
                description: 'Advanced OCR extracts text from any image format'
              },
              {
                icon: '🧮',
                title: 'Step-by-Step',
                description: 'Clear explanations for every solution step'
              },
              {
                icon: '🎥',
                title: 'Video Tutorials',
                description: 'Animated videos demonstrating the solution'
              }
            ].map((feature, idx) => (
              <Card key={idx} className="p-6 hover:shadow-medium transition-all duration-300 hover:-translate-y-1 border-primary/10">
                <div className="text-4xl mb-3">{feature.icon}</div>
                <h3 className="font-semibold text-lg mb-2">{feature.title}</h3>
                <p className="text-sm text-muted-foreground">{feature.description}</p>
              </Card>
            ))}
          </div>

          {/* Supported Topics */}
          <Card className="mt-12 p-8 bg-accent/50 border-primary/10">
            <h3 className="text-xl font-bold mb-4 text-center">Supported Math Topics</h3>
            <div className="flex flex-wrap gap-2 justify-center">
              {['Arithmetic', 'Algebra', 'Geometry', 'Trigonometry', 'Calculus', 'Statistics', 'Linear Algebra', 'Probability'].map((topic) => (
                <span key={topic} className="px-4 py-2 bg-card rounded-full text-sm font-medium border border-primary/20">
                  {topic}
                </span>
              ))}
            </div>
          </Card>
        </div>
      </main>

      {/* History Drawer */}
      <HistoryDrawer open={historyOpen} onOpenChange={setHistoryOpen} />
    </div>
  );
};

export default HomePage;
