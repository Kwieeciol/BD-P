"use client"

import { useAuth } from "@/hooks/use-auth"
import { ReportsTab } from "@/components/admin/reports-tab"
import { UsersTab } from "@/components/admin/users-tab"
import { VenuesTab } from "@/components/admin/venues-tab"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"

export default function AdminPage() {
  const { user } = useAuth()

  if (user?.role !== "admin")
    return (
      <Alert variant="destructive">
        <AlertDescription>
          Panel administratora jest dostępny tylko dla administratorów.
        </AlertDescription>
      </Alert>
    )

  return (
    <div className="flex flex-col gap-6">
      <h1 className="font-heading text-2xl font-semibold">
        Panel administratora
      </h1>
      <Tabs defaultValue="reports">
        <TabsList>
          <TabsTrigger value="reports">Zgłoszenia</TabsTrigger>
          <TabsTrigger value="users">Użytkownicy</TabsTrigger>
          <TabsTrigger value="venues">Lokale</TabsTrigger>
        </TabsList>
        <TabsContent value="reports" className="pt-4">
          <ReportsTab />
        </TabsContent>
        <TabsContent value="users" className="pt-4">
          <UsersTab currentUserId={user.id} />
        </TabsContent>
        <TabsContent value="venues" className="pt-4">
          <VenuesTab />
        </TabsContent>
      </Tabs>
    </div>
  )
}
