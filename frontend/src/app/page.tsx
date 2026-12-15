import { Footer } from "@/components/Footer";
import { HeroSection } from "@/components/HeroSection";
import { Navbar } from "@/components/Navbar";
import { ProblemSection } from "@/components/ProblemSection";
import { TradeModesSection } from "@/components/TradeModesSection";
import { TrustAndAISection } from "@/components/TrustAndAISection";
import { WorkflowSection } from "@/components/WorkflowSection";

export const dynamic = "force-static";

export default function HomePage() {
  return (
    <div className="flex min-h-screen flex-col">
      <Navbar />
      <main className="flex-1">
        <HeroSection />
        <ProblemSection />
        <WorkflowSection />
        <TradeModesSection />
        <TrustAndAISection />
      </main>
      <Footer />
    </div>
  );
}
