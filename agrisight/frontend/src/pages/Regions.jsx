import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { regionsAPI, satelliteProcessingAPI } from '../lib/api';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '../components/ui/table';
import { Input } from '../components/ui/input';
import { Badge } from '../components/ui/badge';
import { formatArea, getVegetationIndexLabel } from '../lib/utils';
import { MapPin, RefreshCcw, Plus, Activity } from 'lucide-react';
import { Toaster, toast } from 'sonner';
import { listFromResponse } from '../lib/geojson';

const Regions = () => {
  const { data, isLoading, isError, refetch, isFetching } = useQuery({
    queryKey: ['regions'],
    queryFn: () => regionsAPI.getRegions(),
  });
  const regions = listFromResponse(data);

  const handleBatchAnalysis = async (regionId) => {
    try {
      const today = new Date();
      const thirtyDaysAgo = new Date();
      thirtyDaysAgo.setDate(today.getDate() - 30);

      const payload = {
        region_id: regionId,
        start_date: thirtyDaysAgo.toISOString().split('T')[0],
        end_date: today.toISOString().split('T')[0]
      };

      toast.info("Initiating batch analysis...");
      await satelliteProcessingAPI.triggerBatchProcessing(payload);
      toast.success("Batch analysis started. Check status in dashboard.");
    } catch (error) {
      console.error(error);
      toast.error("Failed to trigger batch analysis");
    }
  };

  return (
    <div className="space-y-6">
      <Toaster
        theme={document.documentElement.classList.contains('dark') ? 'dark' : 'light'}
        style={{ '--normal-bg': 'var(--popover)', '--normal-text': 'var(--popover-foreground)', '--normal-border': 'var(--border)' }}
      />
      <div className="flex items-center justify-between gap-4 flex-wrap">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Regions</h1>
          <p className="text-gray-600 dark:text-gray-400">The territories AgriSight monitors</p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" onClick={() => refetch()} disabled={isFetching}>
            <RefreshCcw className="h-4 w-4 mr-2" />
            Refresh
          </Button>
          <Button>
            <Plus className="h-4 w-4 mr-2" />
            Add region
          </Button>
        </div>
      </div>

      <Card>
        <CardHeader className="gap-2">
          <CardTitle>All regions</CardTitle>
          <CardDescription>Overview of configured monitoring regions</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="flex items-center justify-between mb-4 gap-3 flex-wrap">
            <Input placeholder="Search regions..." className="max-w-xs" />
          </div>

          {isLoading ? (
            <div className="py-12 text-center text-gray-600 dark:text-gray-400">Loading regions...</div>
          ) : isError ? (
            <div className="py-12 text-center text-red-600">Territories could not be loaded. Reload the page to try again.</div>
          ) : regions.length ? (
            <div className="overflow-x-auto">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Name</TableHead>
                    <TableHead>Area</TableHead>
                    <TableHead>NDVI</TableHead>
                    <TableHead>Updated</TableHead>
                    <TableHead className="text-right">Actions</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {regions.map((region) => (
                    <TableRow key={region.id}>
                      <TableCell className="font-medium flex items-center gap-2">
                        <MapPin className="h-4 w-4 text-gray-400" />
                        {region.name}
                      </TableCell>
                      <TableCell>{formatArea(region.area_hectares != null ? region.area_hectares / 100 : null)}</TableCell>
                      <TableCell>
                        <Badge variant="outline">
                          {getVegetationIndexLabel(region.ndvi, 'NDVI')}
                        </Badge>
                      </TableCell>
                      <TableCell className="text-gray-500">{region.updated_at ? new Date(region.updated_at).toLocaleString() : '—'}</TableCell>
                      <TableCell className="text-right flex justify-end gap-2">
                        <Button variant="outline" size="sm" onClick={() => handleBatchAnalysis(region.id)}>
                          <Activity className="h-3 w-3 mr-1" />
                          Batch
                        </Button>
                        <Button variant="outline" size="sm">View</Button>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
          ) : (
            <div className="py-12 text-center">
              <div className="mx-auto w-12 h-12 rounded-full bg-gray-100 dark:bg-gray-800 flex items-center justify-center">
                <MapPin className="h-6 w-6 text-gray-400" />
              </div>
              <p className="mt-3 text-gray-900 dark:text-white font-medium">No territories yet</p>
              <p className="text-gray-600 dark:text-gray-400">Add a territory to start monitoring it.</p>
              <Button className="mt-4"><Plus className="h-4 w-4 mr-2" />Add region</Button>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
};

export default Regions;
