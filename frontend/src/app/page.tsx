'use client';

import { ChatInterface } from '@/components/ChatInterface';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';

export default function Home() {
  return (
    <div className="max-w-6xl mx-auto">
      <div className="text-center mb-8">
        <h2 className="text-3xl font-bold mb-2">
          Explore Shakespeare's Complete Works with AI
        </h2>
        <p className="text-muted-foreground">
          Ask complex questions about characters, themes, quotes, and more across all of Shakespeare's plays and sonnets
        </p>
      </div>

      <Card className="shadow-xl">
        <CardHeader>
          <CardTitle>Ask Shakespeare AI</CardTitle>
          <CardDescription>
            Our AI has read every play, sonnet, and poem. Ask anything!
          </CardDescription>
        </CardHeader>
        <CardContent className="p-0">
          <ChatInterface />
        </CardContent>
      </Card>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mt-8">
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">37 Plays</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground">
              From Hamlet to The Tempest, explore tragedies, comedies, and histories
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-lg">154 Sonnets</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground">
              Discover the beauty and complexity of Shakespeare's poetry
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Deep Analysis</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground">
              Get literary analysis, character insights, and thematic connections
            </p>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}